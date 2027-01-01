# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuadro para informar de un problema con el informe de Guyrapu.

Una sola razón para cambiar: el cuadro de Informar de un problema. El
informe se arma al abrir con `informe_problema.leer`, el mismo que usa una
aplicación de IA. La app no publica nada: el usuario revisa y envía desde
GitHub.
"""

from __future__ import annotations

import os
import webbrowser
from datetime import datetime

import wx

from guyrapu.core import config, enlace_incidencia, idioma
from guyrapu.core.idioma import N_, _
from guyrapu.mcp import informe_problema
from guyrapu.ui import formulario, paleta
from guyrapu.ui.accesibilidad import anunciar, anunciar_con_sonido
from guyrapu.ui.preferencias_comun import nombre_de_etiqueta
from guyrapu.voice.sound_player import reproducir

TITULO = N_("Informar de un problema")
TITULO_GUARDAR = N_("Guardar informe")
FILTRO = N_("Archivos de texto (*.txt)|*.txt")
# Traductores: {fecha} es AAAA-MM-DD HH-MM, sin dos puntos, que Windows no
# acepta en nombres de archivo.
NOMBRE_PROPUESTO = N_("informe-guyrapu {fecha}.txt")

ROTULO_DESCRIPCION = N_("&Descripción del problema:")
ROTULO_ESPERABAS = N_("Resultado &esperado:")
ROTULO_INFORME = N_("&Informe de Guyrapu:")
BTN_GITHUB = N_("Abrir en &GitHub")
BTN_COPIAR = N_("&Copiar informe")
BTN_GUARDAR = N_("Guardar en &archivo…")
BTN_CERRAR = N_("Cerrar")

TEXTO_COPIADO = N_("Informe copiado.")
TEXTO_ABIERTO = N_("Formulario abierto en el navegador.")
TEXTO_SIN_INFORME = N_(
    "El informe no entra en el enlace: está en el portapapeles. Pégalo en "
    "el campo Informe de Guyrapu del formulario.")
# Traductores: {nombre} es el nombre del archivo elegido.
TEXTO_GUARDADO = N_("Informe guardado en {nombre}.")
TEXTO_NO_GUARDADO = N_("No se pudo guardar el informe.")
# Traductores: {motivo} es el error que dio el registro.
TEXTO_SIN_ARMAR = N_("No se pudo armar el informe: {motivo}")

# Las dos medidas salen de la pieza común: los campos para escribir quedan
# cortos y el informe ocupa el alto del cuadro.
ALTO_CAMPO = formulario.ANCHO_NUMERICO
ALTO_INFORME = formulario.ANCHO_COLUMNA


class DialogoInformeProblema(wx.Dialog):
    """Lo escrito, el informe de Guyrapu y los botones para enviarlo."""

    def __init__(self, parent):
        super().__init__(parent, title=_(TITULO), name="DialogoInformeProblema")
        self._informe = _armar_informe()
        self._crear_controles()
        self.SetEscapeId(wx.ID_CANCEL)
        paleta.pintar_ventana(self)
        self.Centre()
        self.campo_descripcion.SetFocus()

    def _crear_controles(self):
        panel = wx.Panel(self, name="PanelInformeProblema")
        self.panel = panel
        vs = wx.BoxSizer(wx.VERTICAL)

        rotulo_descripcion = wx.StaticText(
            panel, label=_(ROTULO_DESCRIPCION))
        self.campo_descripcion = wx.TextCtrl(
            panel, style=wx.TE_MULTILINE,
            name=nombre_de_etiqueta(_(ROTULO_DESCRIPCION)))
        self.campo_descripcion.SetMinSize((-1, ALTO_CAMPO))
        formulario.agregar_fila(vs, rotulo_descripcion,
                                self.campo_descripcion)

        rotulo_esperado = wx.StaticText(
            panel, label=_(ROTULO_ESPERABAS))
        self.campo_esperado = wx.TextCtrl(
            panel, style=wx.TE_MULTILINE,
            name=nombre_de_etiqueta(_(ROTULO_ESPERABAS)))
        self.campo_esperado.SetMinSize((-1, ALTO_CAMPO))
        formulario.agregar_fila(vs, rotulo_esperado, self.campo_esperado)

        rotulo_informe = wx.StaticText(panel, label=_(ROTULO_INFORME))
        self.campo_informe = wx.TextCtrl(
            panel, style=wx.TE_MULTILINE | wx.TE_READONLY,
            name=nombre_de_etiqueta(_(ROTULO_INFORME)))
        self.campo_informe.SetValue(self._informe)
        self.campo_informe.SetMinSize((-1, ALTO_INFORME))
        formulario.agregar_lista(vs, rotulo_informe, self.campo_informe)

        self.btn_github = wx.Button(
            panel, label=_(BTN_GITHUB),
            name=nombre_de_etiqueta(_(BTN_GITHUB)))
        self.btn_github.Bind(wx.EVT_BUTTON, self._on_github)
        self.btn_copiar = wx.Button(
            panel, label=_(BTN_COPIAR),
            name=nombre_de_etiqueta(_(BTN_COPIAR)))
        self.btn_copiar.Bind(wx.EVT_BUTTON, self._on_copiar)
        self.btn_guardar = wx.Button(
            panel, label=_(BTN_GUARDAR),
            name=nombre_de_etiqueta(_(BTN_GUARDAR)))
        self.btn_guardar.Bind(wx.EVT_BUTTON, self._on_guardar)
        self.btn_cerrar = wx.Button(
            panel, wx.ID_CANCEL, _(BTN_CERRAR), name=_(BTN_CERRAR))
        formulario.agregar_pie(
            vs, [self.btn_cerrar],
            aparte=[self.btn_github, self.btn_copiar, self.btn_guardar],
            igualar=False)
        formulario.ajustar_tamano(self, panel, vs)

    def _valores(self):
        return (self.campo_descripcion.GetValue(),
                self.campo_esperado.GetValue(), self._informe)

    def _on_github(self, event):
        que_paso, esperabas, informe = self._valores()
        url, con_informe = enlace_incidencia.enlace(
            que_paso, esperabas, informe)
        webbrowser.open(url)
        if con_informe:
            anunciar_con_sonido(_(TEXTO_ABIERTO), "listo")
            return
        _copiar(informe)
        anunciar_con_sonido(_(TEXTO_SIN_INFORME), "listo")

    def _on_copiar(self, event):
        que_paso, esperabas, informe = self._valores()
        _copiar(enlace_incidencia.texto_completo(
            que_paso, esperabas, informe))
        anunciar_con_sonido(_(TEXTO_COPIADO), "copiar")

    def _on_guardar(self, event):
        que_paso, esperabas, informe = self._valores()
        try:
            with wx.FileDialog(
                    self, _(TITULO_GUARDAR), wildcard=_(FILTRO),
                    defaultFile=_nombre_propuesto(datetime.now()),
                    style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as cuadro:
                if cuadro.ShowModal() != wx.ID_OK:
                    return
                ruta = cuadro.GetPath()
            try:
                with open(ruta, "w", encoding="utf-8") as archivo:
                    archivo.write(enlace_incidencia.texto_completo(
                        que_paso, esperabas, informe))
            except OSError:
                reproducir("ia_error")
                anunciar(_(TEXTO_NO_GUARDADO))
            else:
                reproducir("listo")
                anunciar(_(TEXTO_GUARDADO).format(
                    nombre=os.path.basename(ruta)))
        finally:
            self.btn_guardar.SetFocus()


def _armar_informe():
    """El informe de esta PC, o el motivo por el que no se pudo armar."""
    contexto = {
        "version": config.APP_VERSION,
        "idioma": idioma.idioma_actual() or idioma.IDIOMA_ORIGINAL,
    }
    try:
        return informe_problema.leer({}, contexto)
    except Exception as exc:
        motivo = " ".join(str(exc).split())
        return _(TEXTO_SIN_ARMAR).format(motivo=motivo)


def _nombre_propuesto(momento):
    return _(NOMBRE_PROPUESTO).format(
        fecha=momento.strftime("%Y-%m-%d %H-%M"))


def _copiar(texto):
    from guyrapu.ui.gui import copiar_al_portapapeles
    copiar_al_portapapeles(texto)


def _ventana_con_foco():
    return wx.Window.FindFocus()


def _devolver_foco(foco, padre):
    try:
        if foco is not None:
            foco.SetFocus()
        else:
            padre.SetFocus()
    except (RuntimeError, AttributeError):
        # La ventana que tenía el foco pudo cerrarse mientras el cuadro
        # estaba abierto; la principal también pudo irse.
        return


def abrir(frame):
    """Abre el cuadro y, al cerrarlo, devuelve el foco a donde estaba."""
    foco = _ventana_con_foco()
    dialogo = DialogoInformeProblema(frame)
    try:
        dialogo.ShowModal()
    finally:
        dialogo.Destroy()
        _devolver_foco(foco, frame)
