# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo se acomoda la ventana principal con conexión y sin ella.

Sin conexión, un bloque centrado con título, enlace, ayuda y botones. Con
conexión, todo eso en una fila y el tipo de vídeo debajo. Los controles son los
mismos y se recorren en el mismo orden: solo cambia dónde los pone el sizer.
"""

from __future__ import annotations

import wx

from guyrapu.core import diagnostico, nombre_msaa
from guyrapu.ui import reproductor_alternadores
from guyrapu.ui import texto_partido
from guyrapu.ui.reproductor_alternadores import rotular_alternador
from guyrapu.ui import titulo_directo
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.tema import _T, _pintar

logger = diagnostico.obtener_logger(__name__)

ANCHO_BLOQUE = 520
ANCHO_REPRODUCTOR = 280
ANCHO_ESTRECHO = 220
ALTO_VIDEO = 158
ALTO_VIDEO_ESTRECHO = 124
ANCHO_RECIENTES = ANCHO_BLOQUE + 16
CORTE_ESTRECHO = 900
ANCHO_BOTON_REPRODUCTOR = 40


class Acomodo:
    """Las dos disposiciones del bloque del enlace, sobre los mismos controles."""

    def __init__(self, panel, titulo, rotulo, campo, botones, ayuda, *,
                 vs=None, zona=None, cuaderno=None, reproductor=None,
                 recientes=None, frame=None, riel=None):
        self._panel = panel
        self._d = panel.FromDIP
        self._titulo, self._rotulo, self._ayuda = titulo, rotulo, ayuda
        self._botones_lista = tuple(botones)
        # El campo y los botones van en su propio sizer: así el marco que se
        # dibuja alrededor del campo se muda con él.
        self._campo = wx.BoxSizer(wx.VERTICAL)
        self._campo.Add(campo, 0, wx.EXPAND)
        self._botones = wx.BoxSizer(wx.HORIZONTAL)
        for indice, boton in enumerate(botones):
            self._botones.Add(boton, 0, wx.LEFT if indice else 0, self._d(8))
        self.bloque = wx.BoxSizer(wx.VERTICAL)
        self._filas = []
        self._conectado = None
        self._vs = vs
        self._zona = zona
        self._cuaderno = cuaderno
        self._reproductor = reproductor
        self._caja = getattr(recientes, "caja", recientes)
        self._frame = frame if frame is not None else panel.GetTopLevelParent()
        self._riel = riel
        self._estrecho = None
        self._titulo_inicio = titulo.GetLabel()
        self._nombre_inicio = titulo.GetName()
        self._ayuda_inicio = titulo.GetHelpText()
        self._tooltip_inicio = titulo.GetToolTip()
        self._nombre_titulo = None
        self._titulo_stream = getattr(self._frame, "_titulo_stream", "")
        self._fuente_rotulo = rotulo.GetFont()
        self._fuente_rotulo_base = self._fuente_rotulo.GetBaseFont()
        self._color_rotulo = rotulo.GetForegroundColour()
        if vs is not None:
            vs.Insert(0, self.bloque, 0, wx.EXPAND, 0)
        if zona is not None:
            self._preparar_zona()
        if frame is not None and reproductor is not None:
            frame.Bind(wx.EVT_SIZE, self._al_redimensionar)
        panel.Bind(wx.EVT_SIZE, self._al_redimensionar_panel)
        for boton in self._botones_lista:
            boton.Bind(wx.EVT_SIZE, self._al_redimensionar_boton)
        if vs is not None:
            self.aplicar(False)

    def _preparar_zona(self):
        sizer = self._zona.GetSizer()
        if sizer is not None:
            sizer.Detach(self._cuaderno)
            sizer.Detach(self._reproductor)
        horizontal = wx.BoxSizer(wx.HORIZONTAL)
        horizontal.Add(self._cuaderno, 1, wx.EXPAND | wx.RIGHT, self._d(20))
        horizontal.Add(self._reproductor, 0, wx.ALIGN_TOP)
        self._zona.SetSizer(horizontal, True)
        if self._vs is not None:
            item = self._vs.GetItem(self._zona)
            if item is not None:
                item.SetFlag(wx.EXPAND | wx.ALL)
                item.SetBorder(self._d(20))

    def _soltar(self):
        """Saca todo del bloque sin destruir los sizers que se reusan."""
        for fila in self._filas:
            for sizer in (self._campo, self._botones):
                fila.Detach(sizer)
            fila.Clear()
        for sizer in (self._campo, self._botones):
            self.bloque.Detach(sizer)
        self.bloque.Clear()
        self._filas = []

    def aplicar(self, conectado):
        self._ajustar_ancho()
        if conectado == self._conectado:
            return
        if self._conectado is not None:
            self._soltar()
        self._conectado = conectado
        if conectado:
            if self._frame is not None:
                self._titulo_stream = getattr(
                    self._frame, "_titulo_stream", self._titulo_stream)
            self._titulo.Show(True)
            self._titulo.SetFont(titulo_directo.fuente(True))
            self._rotulo.SetFont(self._fuente_rotulo_base)
            _pintar(self._rotulo, fg=_T.dim)
            self._preparar_titulo()
            self._en_fila()
        else:
            self._volver_titulo_inicio()
            self._centrado()
        if self._vs is not None:
            self._aplicar_exterior(conectado)
        if conectado and self._frame is not None:
            from guyrapu.ui import gui_construccion
            gui_construccion._programar_alto_chat(self._frame)

    def _preparar_titulo(self, ancho_client=None):
        completo = titulo_directo.texto(self._titulo_stream)
        dc = wx.ClientDC(self._titulo)
        dc.SetFont(self._titulo.GetFont())
        mostrado = titulo_directo.recortar(
            completo, dc, self._ancho_titulo(ancho_client))
        etiqueta = titulo_directo.escapar(mostrado)
        cambio = self._titulo.GetLabel() != etiqueta
        if cambio:
            self._titulo.SetLabel(etiqueta)
        if self._nombre_titulo != completo:
            nombre_accesible(self._titulo, completo)
            self._nombre_titulo = completo
        return cambio

    def _volver_titulo_inicio(self):
        self._titulo.Show(True)
        self._titulo.SetLabel(self._titulo_inicio)
        self._titulo.SetFont(titulo_directo.fuente(False))
        self._titulo.SetName(self._nombre_inicio)
        self._titulo.SetHelpText(self._ayuda_inicio)
        if self._tooltip_inicio is None:
            self._titulo.UnsetToolTip()
        else:
            self._titulo.SetToolTip(self._tooltip_inicio)
        nombre_msaa.quitar(self._titulo.GetHandle())
        self._nombre_titulo = None
        self._rotulo.SetFont(self._fuente_rotulo)
        _pintar(self._rotulo, fg=self._color_rotulo)

    def poner_titulo_stream(self, titulo):
        """Pone el título nuevo del directo, cortado al ancho disponible."""
        self._titulo_stream = titulo or ""
        if self._conectado and self._preparar_titulo():
            self._panel.Layout()

    def _ancho_titulo(self, ancho_client=None):
        if ancho_client is None:
            ancho_client = self._panel.GetClientSize().width
        ancho = self._ancho_contenido(ancho_client) - self._d(40)
        visibles = [boton for boton in self._botones_lista
                    if boton.IsShown()]
        botones = sum(max(boton.GetSize().width, boton.GetBestSize().width)
                      for boton in visibles)
        if len(visibles) > 1:
            botones += self._d(8) * (len(visibles) - 1)
        return max(0, ancho - botones - self._d(8))

    def _aplicar_exterior(self, conectado):
        item = self._vs.GetItem(self.bloque)
        if conectado:
            item.SetFlag(wx.EXPAND | wx.LEFT | wx.RIGHT)
            item.SetBorder(self._d(20))
        else:
            item.SetFlag(wx.ALIGN_CENTER_HORIZONTAL | wx.LEFT |
                         wx.RIGHT | wx.TOP)
            item.SetBorder(self._d(76))
        if self._caja is not None:
            caja = self._vs.GetItem(self._caja)
            if caja is not None:
                caja.SetFlag(wx.ALIGN_CENTER_HORIZONTAL |
                             wx.TOP | wx.BOTTOM)
                caja.SetBorder(self._d(24))
                self._caja.SetMinSize((self._d(ANCHO_RECIENTES), -1))

    def _en_fila(self):
        texto = getattr(self._frame, "_texto_tipo", "") or self._ayuda.GetLabel()
        texto_partido.partir(self._ayuda, texto, self.ancho_texto())
        if not self._conectado:
            return
        self.bloque.SetMinSize((-1, -1))
        tipo = max(self._ayuda.GetMinSize().width, self._ayuda.GetTextExtent(texto).width)
        disponible = self.ancho_texto() - self._rotulo.GetBestSize().width - tipo - 2 * self._d(8)
        derecha = bool(texto) and disponible >= self._d(320)
        if self._filas:
            self._soltar()
        fila_titulo = wx.BoxSizer(wx.HORIZONTAL)
        fila_titulo.Add(self._titulo, 1, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, self._d(8))
        fila_titulo.Add(self._botones, 0, wx.ALIGN_CENTER_VERTICAL)
        fila_enlace = wx.BoxSizer(wx.HORIZONTAL)
        fila_enlace.Add(self._rotulo, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, self._d(8))
        fila_enlace.Add(self._campo, 1, wx.ALIGN_CENTER_VERTICAL)
        self._filas = [fila_titulo, fila_enlace]
        self.bloque.AddSpacer(self._d(12))
        self.bloque.Add(fila_titulo, 0, wx.EXPAND | wx.BOTTOM, self._d(4))
        self.bloque.Add(fila_enlace, 0, wx.EXPAND)
        if derecha:
            fila_enlace.Add(self._ayuda, 0,
                            wx.ALIGN_CENTER_VERTICAL | wx.LEFT, self._d(8))
        else:
            self.bloque.Add(self._ayuda, 0, wx.EXPAND | wx.TOP, self._d(4))

    def _centrado(self):
        self.bloque.SetMinSize((self._d(ANCHO_BLOQUE), -1))
        self.bloque.Add(self._titulo, 0, wx.BOTTOM, self._d(16))
        self.bloque.Add(self._rotulo, 0, wx.BOTTOM, self._d(4))
        self.bloque.Add(self._campo, 0, wx.EXPAND)
        self.bloque.Add(self._ayuda, 0, wx.EXPAND | wx.TOP, self._d(8))
        self.bloque.Add(self._botones, 0, wx.TOP, self._d(16))

    def _ancho_contenido(self, ancho=None):
        if ancho is None:
            ancho = self._panel.GetClientSize().width
        if self._riel is not None:
            ancho -= self._riel.ancho_visible()
        return ancho

    def ancho_texto(self):
        """Ancho al que se parte la ayuda según la disposición vigente."""
        if not self._conectado:
            return self._d(ANCHO_BLOQUE)
        ancho = self._ancho_contenido() - self._d(40)
        return max(self._d(200), ancho)

    def _al_redimensionar(self, event):
        event.Skip()
        self._ajustar_ancho()

    def _al_redimensionar_panel(self, event):
        event.Skip()
        self._ajustar_titulo()

    def _al_redimensionar_boton(self, event):
        event.Skip()
        if self._conectado:
            wx.CallAfter(self._ajustar_titulo)

    def _ajustar_titulo(self, ancho_client=None):
        if not self._conectado or not getattr(self._frame, "_alive", True):
            return
        if self._preparar_titulo(ancho_client):
            self._panel.Layout()

    def _ajustar_ancho(self, ancho=None):
        if ancho is None:
            if self._frame is None:
                return
            ancho = self._frame.GetSize().width
        if self._riel is not None:
            self._riel.ajustar_ancho(ancho)
        if self._frame is not None:
            self._ajustar_titulo(self._frame.GetClientSize().width)
        if self._reproductor is None:
            return
        ancho = ancho - (self._riel.ancho_visible()
                         if self._riel is not None else 0)
        estrecho = ancho < self._d(CORTE_ESTRECHO)
        if estrecho == self._estrecho:
            return
        self._estrecho = estrecho
        acomodar_columna(self._reproductor, estrecho)


def _botones(rep):
    return (rep.btn_play, rep.btn_retro, rep.btn_avanz,
            rep.btn_stop, rep.btn_mute, rep.btn_fs)


def _poner_botones(rep, estrecho):
    d = rep.FromDIP
    sizer = rep._fila_botones
    for boton in _botones(rep):
        contenedor = boton.GetContainingSizer()
        if contenedor is not None:
            contenedor.Detach(boton)
    sizer.Clear(False)
    if estrecho:
        filas = (_botones(rep)[:3], _botones(rep)[3:])
        for indice, fila in enumerate(filas):
            horizontal = wx.BoxSizer(wx.HORIZONTAL)
            for posicion, boton in enumerate(fila):
                horizontal.Add(boton, 0, wx.LEFT if posicion else 0, d(8))
            sizer.Add(horizontal, 0, wx.BOTTOM if indice == 0 else 0, d(8))
        return
    horizontal = wx.BoxSizer(wx.HORIZONTAL)
    for posicion, boton in enumerate(_botones(rep)):
        horizontal.Add(boton, 0, wx.LEFT if posicion else 0, d(8))
    sizer.Add(horizontal, 0)


def acomodar_columna(rep, estrecho):
    """Ajusta la columna del reproductor al ancho de la ventana."""
    if getattr(rep, "_columna_estrecha", None) == estrecho:
        return
    rep._columna_estrecha = estrecho
    d = rep.FromDIP
    ancho = ANCHO_ESTRECHO if estrecho else ANCHO_REPRODUCTOR
    alto = ALTO_VIDEO_ESTRECHO if estrecho else ALTO_VIDEO
    rep._video.SetMinSize((d(ancho), d(alto)))
    rep.SetMinSize((d(ancho), -1))
    _poner_botones(rep, estrecho)
    reproductor_alternadores.acomodar(rep, estrecho)
    rep._aplicar_visibilidad_botones()


def mostrar_video(rep, visible):
    """Muestra u oculta el recuadro del vídeo y reacomoda la columna una vez."""
    visible = bool(visible)
    if getattr(rep, "_video_visible", None) == visible:
        return
    rep._video_visible = visible
    rep._video.Show(visible)
    rep.GetSizer().Show(rep._video, visible)
    rep.Layout()
    padre = rep.GetParent()
    if padre is not None:
        padre.Layout()


def aplicar_visibilidad_botones(rep):
    """Muestra u oculta la fila de botones y reajusta el layout. Ocultos,
    salen además del recorrido de Tab (wx omite las ventanas no visibles)."""
    sizer = rep.GetSizer()
    if sizer is None or not hasattr(rep, "_fila_botones"):
        return
    sizer.Show(rep._fila_botones, rep._botones_visibles, recursive=True)
    rotular_alternador(rep.btn_toggle_botones, rep._botones_visibles)
    rep.Layout()


def ajustar_ancho_estado(rep):
    """Reajusta el salto de línea de lbl_estado al ancho disponible: sin
    esto, un aviso largo (p. ej. el de espera al cargar) se salía de la
    ventana en vez de bajar de línea."""
    if not hasattr(rep, "lbl_estado"):
        return
    try:
        ancho = max(150, rep.GetClientSize().Width - 40)
        # Wrap() mete saltos de línea literales en la etiqueta y solo
        # estrecha, nunca ensancha: al agrandar la ventana el texto seguía
        # partido. Se parte siempre desde el texto original.
        texto = getattr(rep, "_texto_estado", None)
        if texto is None:
            texto = rep.lbl_estado.GetLabel()
        texto_partido.partir(rep.lbl_estado, texto, ancho)
    except Exception as error:
        logger.debug("no se pudo ajustar el texto de estado: %s", error)


def armar_columna(rep):
    """Arma la columna del reproductor y deja sus controles en su lugar."""
    d = rep.FromDIP
    rep._fila_botones = wx.BoxSizer(wx.VERTICAL)
    for boton in _botones(rep):
        boton._solo_icono = True
        boton.SetMinSize((d(ANCHO_BOTON_REPRODUCTOR),
                          d(ANCHO_BOTON_REPRODUCTOR)))
        boton.SetMaxSize((d(ANCHO_BOTON_REPRODUCTOR),
                          d(ANCHO_BOTON_REPRODUCTOR)))
    columna = wx.BoxSizer(wx.VERTICAL)
    columna.Add(rep._titulo_seccion, 0, wx.BOTTOM, d(8))
    columna.Add(rep._video, 0, wx.EXPAND | wx.BOTTOM, d(12))
    columna.Add(rep._fila_botones, 0, wx.BOTTOM, d(12))
    nombres = {hijo.GetName(): hijo for hijo in rep.GetChildren()}
    posicion = nombres["EtiquetaPosicion"]
    volumen = nombres["EtiquetaVolumenReproductor"]
    fila = wx.BoxSizer(wx.HORIZONTAL)
    fila.Add(posicion, 1, wx.ALIGN_CENTER_VERTICAL)
    fila.Add(rep.lbl_tiempo, 0, wx.ALIGN_CENTER_VERTICAL)
    columna.Add(fila, 0, wx.EXPAND)
    columna.Add(rep.sld_pos, 0, wx.EXPAND | wx.BOTTOM, d(8))
    columna.Add(volumen, 0)
    columna.Add(rep.sld_vol, 0, wx.EXPAND | wx.BOTTOM, d(8))
    columna.Add(rep.lbl_estado, 0, wx.EXPAND | wx.BOTTOM, d(12))
    columna.Add(rep._fila_alternadores, 0)
    rep.SetSizer(columna, True)
    acomodar_columna(rep, False)
    mostrar_video(rep, False)
