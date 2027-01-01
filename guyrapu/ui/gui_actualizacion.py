# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Ventana genérica de actualización con estado, progreso y cierre.

No sabe nada de yt-dlp ni de ningún origen concreto: quien la abre le
pone el título, le anuncia cada fase con `estado()` y le mueve la barra
con `progreso()`. No modal, se muestra con `Show()`.
"""

from __future__ import annotations

import threading

import wx

from guyrapu.core import diagnostico
from guyrapu.core.actualizacion import notas_legibles
from guyrapu.core.idioma import _
from guyrapu.core.version_legible import version_legible as _v
from guyrapu.ui import (formulario, paleta, preparar_pasos, tema,
                        texto_a_medida, texto_vestido)
from guyrapu.ui.accesibilidad import anunciar, nombre_accesible
from guyrapu.ui.espera_sonora import EsperaSonora
from guyrapu.ui.guy import estampa
from guyrapu.ui.preferencias_comun import nombre_de_etiqueta
from guyrapu.ui.skin import campos

logger = diagnostico.obtener_logger(__name__)

_SIN_TERMINAR = object()
ANCHO = 860
ALTO = 560
ALTO_SIN_NOVEDADES = 320
MARGEN = preparar_pasos.MARGEN
ANCHO_FRANJA = estampa.ANCHO_FRANJA


def texto_version_nueva(version_nueva, version_instalada, tamanio) -> str:
    """Frase de versión nueva con el peso de la descarga si se sabe."""
    texto = _("Hay una versión nueva, la {nueva}. La instalada es la {instalada}.").format(
        nueva=_v(version_nueva), instalada=_v(version_instalada))
    if tamanio is not None:
        megas = round(tamanio / (1024 * 1024))
        # Traductores: {megas} es el peso de la descarga en megabytes.
        texto += " " + _("La descarga pesa {megas} MB.").format(megas=megas)
    return texto


def traer_al_frente(frame, atributo, foco=None) -> bool:
    """Trae al frente la ventana abierta del atributo y le pone el foco.

    Devuelve si había una abierta. Sin `foco`, enfoca el botón de la acción
    si se ve y, si no, el de cerrar; `foco` nombra el botón que se quiere.
    """
    abierta = getattr(frame, atributo, None)
    if abierta is None or abierta.cerrado:
        return False
    try:
        abierta.Raise()
    except Exception as error:
        logger.debug("no se pudo traer al frente la ventana: %s", error)
    control = (getattr(abierta, foco) if foco is not None else (
        abierta.btn_accion if abierta.btn_accion.IsShown()
        else abierta.btn_cerrar))
    try:
        control.SetFocus()
    except Exception as error:
        logger.debug("no se pudo enfocar el botón: %s", error)
    return True


class DialogoActualizacion(wx.Dialog):
    _espera_habilitada = True
    _espera_activa = False

    def __init__(self, parent, titulo, con_novedades=True):
        super().__init__(parent, title=titulo,
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
                         name="DialogoActualizacion")
        self._cerrado = False
        self._cancelado = threading.Event()
        self._accion = None
        self._ultimo_texto = None
        self._con_novedades = con_novedades
        self.estampa = None

        panel = wx.Panel(self, name="PanelActualizacion")
        self.panel = panel
        horizontal = wx.BoxSizer(wx.HORIZONTAL)
        contenido = wx.BoxSizer(wx.VERTICAL)
        self._crear_estado_y_progreso(panel, contenido)
        self._crear_novedades(panel, contenido)
        self._crear_botones(panel, contenido)
        if not tema.ALTO_CONTRASTE:
            self.estampa = estampa.EstampaGuy(panel)
            self.estampa.SetMinSize((ANCHO_FRANJA, -1))
            horizontal.Add(self.estampa, 0, wx.EXPAND)
        # El cuadro de texto suma un píxel de margen interior a su izquierda.
        izquierda = MARGEN - 1 - (
            0 if tema.ALTO_CONTRASTE else campos.MARGEN_X)
        horizontal.AddSpacer(izquierda)
        horizontal.Add(contenido, 1,
                       wx.EXPAND | wx.TOP | wx.BOTTOM | wx.RIGHT, MARGEN)
        panel.SetSizer(horizontal)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND)
        self.SetSizer(marco)
        alto = ALTO if con_novedades else ALTO_SIN_NOVEDADES
        self.SetClientSize((ANCHO, alto))
        panel.Layout()
        self.Layout()
        paleta.pintar_ventana(self)
        texto_a_medida.a_medida(
            self.txt_estado, 1, 4 if con_novedades else 5,
            tramos=texto_vestido.tramos_de_estado)
        self.panel.Layout()
        self.Layout()
        self.Centre()
        self.btn_cerrar.Bind(wx.EVT_BUTTON, self._al_cerrar)
        self.Bind(wx.EVT_CLOSE, self._al_cerrar)
        try:
            self.btn_cerrar.SetFocus()
        except Exception as error:
            logger.debug("no se pudo enfocar el cierre: %s", error)

    def _crear_estado_y_progreso(self, panel, vs) -> None:
        self.txt_estado = wx.TextCtrl(
            panel, value="",
            style=(wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_NO_VSCROLL
                   | wx.TE_RICH2),
            # Traductores: nombre del cuadro de estado.
            name=_("Estado"))
        self.txt_estado.SetMinSize((380, -1))
        setattr(self.txt_estado, campos.MARCA_SIN_BORDE, True)
        # Traductores: nombre del cuadro de estado.
        nombre_accesible(self.txt_estado, _("Estado"))
        vs.Add(self.txt_estado, 0, wx.EXPAND)
        vs.AddSpacer(formulario.ENTRE_CASILLAS)

        # Traductores: nombre de la barra de progreso.
        self.gauge = wx.Gauge(panel, range=100, name=_("Progreso"))
        # Traductores: nombre de la barra de progreso.
        nombre_accesible(self.gauge, _("Progreso"))
        vs.Add(self.gauge, 0, wx.EXPAND | wx.LEFT | wx.RIGHT,
               campos.MARGEN_X)
        self.gauge.Hide()
        self._espera = EsperaSonora(self)

    def _crear_novedades(self, panel, vs) -> None:
        self.txt_notas = wx.TextCtrl(
            panel, value="",
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2,
            # Traductores: nombre del cuadro de novedades.
            name=_("Novedades"))
        setattr(self.txt_notas, campos.MARCA_SIN_BORDE, True)
        # Traductores: nombre del cuadro de novedades.
        nombre_accesible(self.txt_notas, _("Novedades"))
        vs.Add(self.txt_notas, 1,
               wx.EXPAND | wx.TOP | wx.RESERVE_SPACE_EVEN_IF_HIDDEN,
               formulario.CONTROL_A_ETIQUETA)
        self.txt_notas.Hide()

    def _crear_botones(self, panel, vs) -> None:
        # Traductores: nombre del botón de acción; no se oye porque nace oculto.
        self.btn_accion = wx.Button(panel, wx.ID_ANY, "", name=_("Acción"))
        self.btn_accion.Hide()

        # Traductores: botón para cerrar la ventana.
        self.btn_cerrar = wx.Button(panel, wx.ID_CANCEL, _("&Cerrar"), name=_("Cerrar"))
        formulario.agregar_pie(vs, [self.btn_accion, self.btn_cerrar])

    @property
    def cerrado(self) -> bool:
        return self._cerrado

    @property
    def cancelado(self) -> threading.Event:
        return self._cancelado

    def Show(self, show=True):
        paleta.pintar_ventana(self)
        resultado = super().Show(show)
        if show:
            try:
                self.btn_cerrar.SetFocus()
            except Exception as error:
                logger.debug("no se pudo enfocar el cierre: %s", error)
        return resultado

    def estado(self, texto, sonido=_SIN_TERMINAR) -> None:
        texto_vestido.estado(self.txt_estado, texto)
        anunciar(texto)
        if sonido is _SIN_TERMINAR:
            self._empezar_espera()
        else:
            self.terminar_espera(sonido)

    def avance(self, texto) -> None:
        """Cambia el estado sin anunciar ni sonar."""
        texto_vestido.estado(self.txt_estado, texto)

    def avanzar(self, porcentaje, frase) -> None:
        """Mueve la barra y cambia el estado cada decena, sin anunciar."""
        self.progreso(porcentaje)
        if porcentaje is None:
            return
        anterior = self._ultimo_texto
        if (anterior is not None and porcentaje < anterior + 10
                and porcentaje != 100):
            return
        self._ultimo_texto = porcentaje
        self.avance(frase.format(porcentaje=porcentaje))

    def reiniciar_avance(self) -> None:
        """Empieza de cero la cuenta del texto de avance."""
        self._ultimo_texto = None

    def _empezar_espera(self) -> None:
        if not self._espera_habilitada or self._espera_activa:
            return
        self._espera.empezar()
        self._espera_activa = True

    def terminar_espera(self, sonido) -> None:
        self._espera_habilitada = False
        self._espera_activa = False
        self._espera.terminar(sonido)

    def progreso(self, porcentaje) -> None:
        if porcentaje is None:
            self._mostrar_barra(True)
            self.gauge.Pulse()
            return
        valor = int(porcentaje)
        self.gauge.SetValue(valor)
        self._mostrar_barra(1 <= valor <= 99)
        if valor in (0, 100):
            self.terminar_espera(None)

    def _mostrar_barra(self, visible) -> None:
        if self.gauge.IsShown() == visible:
            return
        self.gauge.Show(visible)
        self._reajustar()

    def _reajustar(self) -> None:
        try:
            self.panel.Layout()
            self.Layout()
            # Al moverse los botones, Windows deja sin pintar parte del texto.
            self.txt_notas.Refresh()
        except Exception as error:
            logger.debug("no se pudo repartir la ventana: %s", error)

    def notas(self, texto) -> None:
        limpio = notas_legibles(texto)
        if limpio:
            self.txt_notas.Show()
        else:
            self.txt_notas.Hide()
        texto_vestido.novedades(self.txt_notas, limpio)
        self._reajustar()

    def _ajustar_botones(self) -> None:
        botones = (self.btn_accion, self.btn_cerrar)
        for boton in botones:
            boton.InvalidateBestSize()
        ancho = max([formulario.ANCHO_MINIMO_BOTON]
                    + [boton.GetBestSize().GetWidth() for boton in botones])
        for boton in botones:
            minimo = boton.GetMinSize()
            boton.SetMinSize((ancho, minimo.height))
        grupo = (botones, tuple(boton.GetLabel() for boton in botones))
        for boton in botones:
            setattr(boton, "_grupo_ancho", grupo)

    def etiqueta_cerrar(self, etiqueta) -> None:
        self.btn_cerrar.SetLabel(etiqueta)
        self.btn_cerrar.SetName(nombre_de_etiqueta(etiqueta))
        self._ajustar_botones()
        self._reajustar()

    def ofrecer_accion(self, etiqueta, al_pulsar) -> None:
        self._accion = al_pulsar
        self.btn_accion.SetLabel(etiqueta)
        self.btn_accion.SetName(nombre_de_etiqueta(etiqueta))
        try:
            self.btn_accion.Unbind(wx.EVT_BUTTON)
        except Exception as error:
            logger.debug("no se pudo soltar la acción anterior: %s", error)
        self.btn_accion.Bind(
            wx.EVT_BUTTON, lambda _event: self._accion())
        self.btn_accion.Show()
        tema.boton_principal(self.btn_accion)
        tema.boton_secundario(self.btn_cerrar)
        self._ajustar_botones()
        self._reajustar()
        try:
            self.btn_accion.SetFocus()
        except Exception as error:
            logger.debug("no se pudo enfocar la acción: %s", error)
        self.terminar_espera(None)

    def quitar_accion(self) -> None:
        self._accion = None
        self.btn_accion.Hide()
        self._reajustar()
        self._espera_habilitada = True
        try:
            self.btn_cerrar.SetFocus()
        except Exception as error:
            logger.debug("no se pudo enfocar el cierre: %s", error)

    def en_hilo_principal(self, funcion, *args) -> None:
        def _envoltura():
            # Destruida sin cerrarse, sus controles ya no existen.
            if not self or self._cerrado:
                return
            funcion(*args)

        wx.CallAfter(_envoltura)

    def _al_cerrar(self, event) -> None:
        self._cerrado = True
        self._espera.detener()
        try:
            self._cancelado.set()
        except Exception as error:
            logger.debug("no se pudo avisar la cancelación: %s", error)
        try:
            self.Destroy()
        except Exception as error:
            logger.debug("no se pudo destruir la ventana: %s", error)
