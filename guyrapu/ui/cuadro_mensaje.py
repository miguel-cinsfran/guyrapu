# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuadro de mensaje propio con la letra, los colores y los botones de la app."""

from __future__ import annotations

import wx

try:
    import winsound
except ImportError:
    winsound = None

from guyrapu.core import diagnostico
from guyrapu.core.idioma import _
from guyrapu.ui import formulario, paleta, tecla_escape, tema, texto_de_cuadro
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.skin import letra

logger = diagnostico.obtener_logger(__name__)

# Bit propio del estilo: no coincide con los que usa wx.MessageDialog.
PELIGRO = 1 << 28


def _tipo_icono(estilo):
    if estilo & (PELIGRO | wx.ICON_ERROR):
        return "error"
    if estilo & wx.ICON_WARNING:
        return "advertencia"
    if estilo & wx.ICON_INFORMATION:
        return "informacion"
    return "pregunta"


def colores_de_icono(tipo):
    """Devuelve (relleno, signo, borde) del círculo, según el tipo."""
    if tema.ALTO_CONTRASTE:
        if tipo in ("pregunta", "informacion"):
            return (wx.SystemSettings.GetColour(wx.SYS_COLOUR_INFOBK),
                    wx.SystemSettings.GetColour(wx.SYS_COLOUR_INFOTEXT), None)
        if tipo == "advertencia":
            return (wx.SystemSettings.GetColour(wx.SYS_COLOUR_BTNFACE),
                    wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOWTEXT),
                    None)
        color = wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOWTEXT)
        return None, color, color
    if tipo in ("pregunta", "informacion"):
        return tema._T.soft, tema._T.accent, None
    if tipo == "advertencia":
        return tema._T.edge, tema._T.text, None
    return None, tema._T.red, tema._T.red


def _sonido_de(estilo):
    for bandera, sonido in ((wx.ICON_ERROR, 0x10),
                            (wx.ICON_WARNING, 0x30),
                            (wx.ICON_INFORMATION, 0x40),
                            (wx.ICON_QUESTION, 0x20)):
        if estilo & bandera:
            return sonido
    return 0


def _etiquetas(estilo):
    if estilo & wx.YES_NO:
        botones = [(wx.ID_YES, _("&Sí")), (wx.ID_NO, _("&No"))]
    else:
        botones = [(wx.ID_OK, _("&Aceptar"))]
    if estilo & wx.CANCEL:
        botones.append((wx.ID_CANCEL, _("&Cancelar")))
    return botones


def _ids_de_control(estilo, botones):
    ids = [identificador for identificador, _etiqueta in botones]
    if estilo & wx.CANCEL_DEFAULT and wx.ID_CANCEL in ids:
        defecto = wx.ID_CANCEL
    elif estilo & wx.NO_DEFAULT and wx.ID_NO in ids:
        defecto = wx.ID_NO
    else:
        defecto = ids[0]
    escape = wx.ID_CANCEL if wx.ID_CANCEL in ids else wx.ID_NO if wx.ID_NO in ids else ids[0]
    return defecto, escape


class CuadroMensaje(wx.Dialog):
    """Mismo contrato que wx.MessageDialog, con el aspecto de Guyrapu."""

    def __init__(self, padre, mensaje, titulo, estilo=wx.OK):
        self._estilo = estilo
        self._mensaje = mensaje
        self._titulo = titulo
        self._tipo = _tipo_icono(estilo)
        self._peligro = bool(estilo & PELIGRO)
        self._principal_texto, self._resto_texto = texto_de_cuadro.partir(
            mensaje)
        self._ancho_texto = 600 if len(mensaje) > 500 else 440
        self._sobre_padre = isinstance(padre, wx.Window)
        self._config = _etiquetas(estilo)
        self._id_default, self._id_escape = _ids_de_control(
            estilo, self._config)
        super().__init__(
            padre, title=titulo,
            style=wx.DEFAULT_DIALOG_STYLE | wx.FRAME_NO_TASKBAR,
            name="CuadroMensaje")
        pantalla = self.GetParent() if self._sobre_padre else 0
        self._pantalla = wx.Display(pantalla).GetClientArea()
        self._construir(False)
        if self._resto_texto and self.GetSize().height > self._pantalla.height:
            self.__dict__.pop("_controles_skin", None)
            self._panel.Destroy()
            self._construir(True)
            self._ajustar_campo_al_alto()
        if self._sobre_padre:
            self.CentreOnParent()
        else:
            self.Centre()
        self.Bind(wx.EVT_CHAR_HOOK, self._al_tecla)
        self.Bind(wx.EVT_KEY_DOWN, self._al_tecla)
        self.Bind(wx.EVT_CLOSE, self._al_cerrar)
        self.Bind(wx.EVT_SHOW, self._al_mostrar)
        self._boton_por_defecto.SetFocus()

    def _construir(self, con_texto):
        self._panel = wx.Panel(self, name="PanelCuadroMensaje")
        self.principal = None
        self.resto = None
        if self._principal_texto:
            self.principal = wx.StaticText(
                self._panel,
                label=self._principal_texto.replace("&", "&&"))
        if self._resto_texto and con_texto:
            self.resto = wx.TextCtrl(
                self._panel, value=self._resto_texto,
                style=wx.TE_MULTILINE | wx.TE_READONLY | wx.BORDER_NONE,
                name=_("Mensaje"))
            nombre_accesible(self.resto, _("Mensaje"))
            self.resto.Bind(wx.EVT_KEY_DOWN, self._al_tecla)
        elif self._resto_texto:
            self.resto = wx.StaticText(
                self._panel, label=self._resto_texto.replace("&", "&&"))
        self._botones = []
        for identificador, etiqueta in self._config:
            nombre = wx.Control.RemoveMnemonics(etiqueta)
            boton = wx.Button(
                self._panel, id=identificador, label=etiqueta, name=nombre)
            nombre_accesible(boton, nombre)
            boton.Bind(wx.EVT_BUTTON,
                       lambda _evento, i=identificador: self._terminar(i))
            boton.Bind(wx.EVT_KEY_DOWN, self._al_tecla)
            self._botones.append(boton)
        self._panel.Bind(wx.EVT_PAINT, self._al_pintar)
        paleta.pintar_ventana(self)
        self._aplicar_fuentes()
        self._armar_sizer()
        self._boton_por_defecto = next(
            boton for boton in self._botones
            if boton.GetId() == self._id_default)
        self._boton_por_defecto.SetDefault()
        self.SetEscapeId(self._id_escape)
        self._pintar_botones()

    def _aplicar_fuentes(self):
        ancho = self.FromDIP(self._ancho_texto)
        if self.principal is not None:
            self.principal.SetFont(letra.fuente(20, True))
            self.principal.Wrap(ancho)
            self.principal.SetMinSize((ancho, -1))
        if self.resto is not None:
            self.resto.SetFont(letra.fuente(17))
            if isinstance(self.resto, wx.TextCtrl):
                self.resto.SetMinSize((ancho, self.FromDIP(60)))
            else:
                self.resto.Wrap(ancho)
                self.resto.SetMinSize((ancho, -1))

    def _armar_sizer(self):
        contenido = wx.BoxSizer(wx.VERTICAL)
        fila = wx.BoxSizer(wx.HORIZONTAL)
        fila.Add(self.FromDIP(44), self.FromDIP(44))
        columna = wx.BoxSizer(wx.VERTICAL)
        if self.principal is not None:
            columna.Add(self.principal, 0, wx.EXPAND)
        if self.resto is not None:
            if self.principal is not None:
                columna.Add(self.resto, 0, wx.EXPAND | wx.TOP,
                            self.FromDIP(8))
            else:
                columna.Add(self.resto, 0, wx.EXPAND)
        fila.Add(columna, 0, wx.EXPAND | wx.LEFT, self.FromDIP(16))
        contenido.Add(fila, 0, wx.EXPAND)
        contenido.AddSpacer(self.FromDIP(8))
        alturas = [boton.GetMinSize().height for boton in self._botones]
        formulario.agregar_pie(contenido, self._botones)
        for boton, alto in zip(self._botones, alturas):
            if alto > 0:
                boton.SetMinSize((boton.GetMinSize().width, alto))
        exterior = wx.BoxSizer(wx.VERTICAL)
        exterior.Add(contenido, 1, wx.EXPAND | wx.ALL, self.FromDIP(24))
        self._panel.SetSizer(exterior)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(self._panel, 1, wx.EXPAND)
        self.SetSizer(marco)
        self._panel.Layout()
        self.Layout()
        self.Fit()

    def _pintar_botones(self):
        for indice, boton in enumerate(self._botones):
            if indice:
                tema.boton_secundario(boton)
            elif self._peligro:
                tema.boton_peligro(boton)
            else:
                tema.boton_principal(boton)

    def _ajustar_campo_al_alto(self):
        area = self._pantalla
        extra = self.GetSize().height - self.GetClientSize().height
        cliente = self.GetClientSize()
        otros = cliente.height - self.resto.GetSize().height
        disponible = max(self.FromDIP(48), area.height - extra - otros)
        self.resto.SetMinSize((self.FromDIP(self._ancho_texto), disponible))
        self._panel.Layout()
        self.Layout()
        self.Fit()
        sobra = self.GetSize().height - area.height
        if sobra > 0:
            cliente = self.GetClientSize()
            self.SetClientSize(
                (cliente.width, max(1, cliente.height - sobra)))
            self.Layout()

    def _al_pintar(self, _evento):
        panel = self._panel
        dc = wx.PaintDC(panel)
        if tema.ALTO_CONTRASTE:
            fondo = wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOW)
        else:
            fondo = panel.GetBackgroundColour()
        dc.SetBackground(wx.Brush(fondo))
        dc.Clear()
        gc = wx.GraphicsContext.Create(dc)
        if gc is None:
            return
        x = radial = panel.FromDIP(24)
        diametro = panel.FromDIP(44)
        relleno, signo, borde = colores_de_icono(self._tipo)
        if borde is not None:
            grosor = panel.FromDIP(2)
            pluma = wx.GraphicsPenInfo(borde).Width(grosor)
            gc.SetPen(gc.CreatePen(pluma))
            gc.SetBrush(wx.TRANSPARENT_BRUSH)
            gc.DrawEllipse(x + grosor / 2, radial + grosor / 2,
                           diametro - grosor, diametro - grosor)
        else:
            gc.SetPen(wx.TRANSPARENT_PEN)
            gc.SetBrush(wx.Brush(relleno))
            gc.DrawEllipse(x, radial, diametro, diametro)
        simbolo = {"pregunta": "?", "informacion": "i"}.get(
            self._tipo, "!")
        gc.SetFont(letra.fuente(24, True), signo)
        ancho, alto = gc.GetTextExtent(simbolo)
        gc.DrawText(simbolo, x + (diametro - ancho) / 2,
                    radial + (diametro - alto) / 2)

    def _al_mostrar(self, evento):
        if evento.IsShown() and getattr(self, "_boton_por_defecto", None):
            self._boton_por_defecto.SetFocus()
        evento.Skip()

    def _al_cerrar(self, evento):
        if self.IsModal():
            self.EndModal(self._id_escape)
        else:
            evento.Skip()

    def _al_tecla(self, evento):
        codigo = evento.GetKeyCode()
        mods = evento.GetModifiers()
        if tecla_escape.es_escape(codigo):
            self._terminar(self._id_escape)
            return
        if codigo in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
            actual = self._indice_actual()
            destino = (self._id_default if actual is None
                       else self._botones[actual].GetId())
            self._terminar(destino)
            return
        if mods & wx.MOD_CONTROL and codigo in (3, ord("C"), ord("c")):
            self._copiar()
            return
        if codigo == wx.WXK_TAB:
            self._mover_foco(-1 if mods & wx.MOD_SHIFT else 1)
            return
        if codigo in (wx.WXK_LEFT, wx.WXK_UP, wx.WXK_RIGHT, wx.WXK_DOWN):
            atras = codigo in (wx.WXK_LEFT, wx.WXK_UP)
            self._mover_foco(-1 if atras else 1)
            return
        if mods & wx.MOD_ALT and 0 <= codigo < 0x110000:
            letra = chr(codigo).lower()
            for boton in self._botones:
                if self._acceso_de(boton.GetLabel()) == letra:
                    self._terminar(boton.GetId())
                    return
        evento.Skip()

    def _acceso_de(self, etiqueta):
        texto = etiqueta.replace("&&", "\0")
        indice = texto.find("&")
        if indice < 0 or indice + 1 >= len(texto):
            return None
        letra = texto[indice + 1]
        return None if letra == "\0" else letra.lower()

    def _indice_actual(self):
        foco = wx.Window.FindFocus()
        if foco is None:
            return None
        for indice, boton in enumerate(self._botones):
            if foco.GetId() == boton.GetId():
                return indice
        return None

    def _mover_foco(self, paso):
        actual = self._indice_actual()
        if actual is None:
            destino = 0 if paso > 0 else len(self._botones) - 1
        else:
            destino = (actual + paso) % len(self._botones)
        self._botones[destino].SetFocus()

    def _copiar(self):
        texto = f"{self._titulo}\n\n{self._mensaje}"
        try:
            if not wx.TheClipboard.Open():
                return
            try:
                wx.TheClipboard.SetData(wx.TextDataObject(texto))
                wx.TheClipboard.Flush()
            finally:
                wx.TheClipboard.Close()
        except Exception as exc:
            logger.debug("No se pudo copiar el cuadro de mensaje: %s", exc)

    def _terminar(self, identificador):
        if self.IsModal():
            self.EndModal(identificador)
        else:
            self.Hide()

    def _cambiar_etiquetas(self, cambios):
        for boton in self._botones:
            etiqueta = cambios.get(boton.GetId())
            if etiqueta is None:
                continue
            boton.SetLabel(etiqueta)
            nombre_accesible(
                boton, wx.Control.RemoveMnemonics(etiqueta))
        self._recalcular_pie()
        self._panel.Layout()
        self.Layout()
        self.Fit()

    def _recalcular_pie(self):
        altos = [boton.GetMinSize().height for boton in self._botones]
        ancho = max([formulario.ANCHO_MINIMO_BOTON]
                    + [boton.GetBestSize().GetWidth()
                       for boton in self._botones])
        grupo = (tuple(self._botones),
                 tuple(boton.GetLabel() for boton in self._botones))
        for boton, alto in zip(self._botones, altos):
            boton.SetMinSize((ancho, alto))
            setattr(boton, "_grupo_ancho", grupo)

    def SetOKCancelLabels(self, etiqueta_ok, etiqueta_cancel):
        self._cambiar_etiquetas({
            wx.ID_OK: etiqueta_ok, wx.ID_CANCEL: etiqueta_cancel})

    def SetYesNoCancelLabels(self, etiqueta_si, etiqueta_no,
                             etiqueta_cancelar):
        self._cambiar_etiquetas({
            wx.ID_YES: etiqueta_si, wx.ID_NO: etiqueta_no,
            wx.ID_CANCEL: etiqueta_cancelar})

    def SetOKLabel(self, etiqueta_ok):
        self._cambiar_etiquetas({wx.ID_OK: etiqueta_ok})

    def ShowModal(self):
        if winsound is not None:
            try:
                winsound.MessageBeep(_sonido_de(self._estilo))
            except Exception as exc:
                logger.debug(
                    "No se pudo sonar el cuadro de mensaje: %s", exc)
        self._boton_por_defecto.SetFocus()
        return super().ShowModal()
