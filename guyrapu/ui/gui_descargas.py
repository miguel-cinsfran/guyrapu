# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Diálogo «Administrador de descargas» (yt-dlp), accesible y nativo.

Diálogo modal con dos pestañas: buscar en YouTube y ver la cola con
progreso y acciones por ítem. El motor puro está en `descargas.py`
(sin wx); este módulo monta la UI y refresca la cola con un
temporizador.

Accesibilidad (regla de oro NVDA):
  - Cada control interactivo tiene `name=` accesible.
  - Los errores avisan con sonido, anuncio y texto en la columna
    Estado del `ListCtrl`. Nunca se re-lanza una excepción fuera
    del hilo de descarga.
  - Toda mutación de la GUI desde el hilo de descarga va con `wx.CallAfter`.

Apertura: `abrir(parent, url_inicial=None, abrir_en_app=None, musica=None)`
desde `gui._abrir_descargas`.
"""
from __future__ import annotations

from datetime import datetime

import wx

from guyrapu.core import diagnostico
from guyrapu.core import config as cfg
from guyrapu.core import paths
from guyrapu.core.idioma import _
from guyrapu.downloads.descargas import gestor
from guyrapu.downloads import estados_descarga
from guyrapu.downloads import filas_descargas
from guyrapu.downloads.motivo_error import frase_aviso_descarga
from guyrapu.downloads import historial_descargas
from guyrapu.downloads.opciones_formato import transitorias_de
from guyrapu.ui.banda_descargas import BandaDescargas
from guyrapu.ui.descargas_buscador import PaginaBuscador
from guyrapu.ui.descargas_listas import PaginaDescargas
from guyrapu.ui.buscador_acciones import anunciar_agregados
from guyrapu.ui.descargas_acciones import ofrecer_carpeta
from guyrapu.ui.gui import anunciar
from guyrapu.ui import (ayuda_manual, confirmar, formulario, paleta,
                        recordar_lugar, temporizador)
from guyrapu.ui.accesibilidad import enlazar_anuncio_de_pestana
from guyrapu.voice import sound_player as _snd

logger = diagnostico.obtener_logger(__name__)


# Fines seguidos sin que la cola termine: con dos o más y la cola
# terminada, el aviso nombra la cola y el contador vuelve a 0.
_finales_seguidos = 0
_carpeta_a_ofrecer = ""
# Cada 500 ms el diálogo abierto vuelca el estado del gestor a sus filas.
INTERVALO_REFRESCO_MS = 500

# El diálogo abierto (si lo hay) y los ítems ya llevados al historial. Viven a
# nivel de módulo porque las descargas sobreviven al diálogo: una que termina
# con el gestor cerrado también tiene que entrar en el historial.
_dialogo_activo = None
_registrados: set[str] = set()


def _pedidos_nuevos(pedidos, padre) -> list:
    """Los pedidos que entran: si alguno ya está en el historial, pregunta.

    Con No entran solo los nuevos. Sin repetidos no pregunta nada.
    """
    historial = historial_descargas.cargar(paths.historial_descargas())
    repetidos = [u for u in pedidos if filas_descargas.ya_descargado(u, historial)]
    if not repetidos:
        return list(pedidos)
    if len(repetidos) == 1:
        pregunta = _("Este vídeo ya está en el historial. ¿Agregar de todos modos?")
        etiqueta_si, etiqueta_no = _("&Agregar"), _("&No agregar")
    else:
        pregunta = _("{cantidad} ya están en el historial. ¿Agregar de todos modos?").format(
            cantidad=len(repetidos))
        etiqueta_si, etiqueta_no = _("&Agregar todos"), _("Solo los &nuevos")
    if confirmar.preguntar(padre, pregunta, _("Administrador de descargas"),
                           etiqueta_si, etiqueta_no, predeterminado_si=False):
        return list(pedidos)
    return [u for u in pedidos if u not in repetidos]


def registrar_historial(item, estado: str, ruta=None) -> dict | None:
    """Persiste el fin de una descarga en el historial. Devuelve la entrada,
    o None si ese ítem ya estaba registrado."""
    if item is None or item.id in _registrados:
        return None
    _registrados.add(item.id)
    ruta = ruta or paths.historial_descargas()
    entrada = {
        "id": item.id,
        "fecha": datetime.now().isoformat(timespec="seconds"),
        "nombre": item.nombre or item.url,
        "url": item.url,
        "estado": estado,
        "carpeta": item.carpeta or cfg.obtener_opciones_descarga().get("carpeta", ""),
        "ruta": item.rutas[0] if item.rutas else "",
    }
    entradas = historial_descargas.agregar(historial_descargas.cargar(ruta), entrada)
    historial_descargas.guardar(ruta, entradas)
    return entrada


def _fin_descarga_en_gui(estado: str, mensaje: str, nombre: str, item) -> None:
    """Parte del aviso de fin que toca wx: corre en el hilo de la GUI."""
    global _finales_seguidos, _carpeta_a_ofrecer
    ficha = estados_descarga.estado_de(estado)
    procesando = estado == estados_descarga.PROCESANDO
    if procesando or (ficha is not None and ficha.activa):
        en_curso = (estados_descarga.SONIDO_PROCESANDO if procesando
                    else ficha.sonido)
        try:
            if en_curso:
                _snd.reproducir(en_curso)
        except Exception as error:
            logger.debug("no se pudo reproducir el aviso en curso: %s", error)
        return
    frase = frase_aviso_descarga(estado, mensaje, nombre)
    if not frase:
        return
    sonido = getattr(ficha, "sonido", None) or "descarga_cancelada"
    if estado in estados_descarga.FINALES:
        _finales_seguidos += 1
        if filas_descargas.cola_terminada(gestor().lista()):
            if _finales_seguidos >= 2:
                if estado == estados_descarga.COMPLETADO:
                    sonido = "cola_descargas_terminada"
                frase = _("{frase}. Cola de descargas terminada").format(frase=frase)
            _finales_seguidos = 0
    try:
        _snd.reproducir(sonido)
    except Exception as error:
        logger.debug("no se pudo reproducir el aviso de descarga: %s", error)
    anunciar(frase)
    if estado not in estados_descarga.FINALES:
        return
    if _cerrar_tanda(estado, item):
        ofrecer_carpeta(_carpeta_a_ofrecer, _dialogo_activo)
        _carpeta_a_ofrecer = ""


def _cerrar_tanda(estado: str, item) -> bool:
    global _carpeta_a_ofrecer
    entrada = registrar_historial(item, estado)
    if entrada is not None and _dialogo_activo is not None and _dialogo_activo._alive:
        _dialogo_activo.pagina_descargas.agregar_entrada(entrada)
    if estado == estados_descarga.COMPLETADO and item is not None:
        _carpeta_a_ofrecer = item.carpeta or cfg.obtener_opciones_descarga().get("carpeta", "")
    return filas_descargas.cola_terminada(gestor().lista())


def _avisar_fin_descarga(estado: str, mensaje: str, nombre: str, item=None) -> None:
    # Llega desde el hilo de descarga: el sonido, el anuncio y el historial
    # (que toca el ListCtrl del diálogo) van al hilo de la GUI.
    wx.CallAfter(_fin_descarga_en_gui, estado, mensaje, nombre, item)


class GestorDescargasDialog(wx.Dialog):
    """Diálogo principal del gestor de descargas."""

    def __init__(self, parent, url_inicial=None, abrir_en_app=None, musica=None):
        global _dialogo_activo
        super().__init__(
            parent, title=_("Administrador de descargas"),
            size=(940, 700),
            style=(wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
                   | wx.MAXIMIZE_BOX),
            name="DialogoGestorDescargas")
        area = wx.Display().GetClientArea()
        self.SetMinSize((min(940, area.width), min(700, area.height)))
        self._alive = True
        self._abrir_en_app, self._musica = abrir_en_app, musica
        self._opciones = cfg.obtener_opciones_descarga()
        self._gestor = gestor()
        gestor().suscribir_fin(_avisar_fin_descarga)
        self._build_ui()
        ayuda_manual.enlazar(self, "descargas")
        self.Bind(wx.EVT_CLOSE, self._on_cerrar)
        # Las filas repobladas al reabrir no tienen callbacks (eran cierres del
        # diálogo anterior): un temporizador vuelca el estado del gestor.
        self._temporizador = temporizador.repetido(self, self._on_refresco)
        self._temporizador.Start(INTERVALO_REFRESCO_MS)
        self.Bind(wx.EVT_WINDOW_DESTROY, self._al_destruir)
        _dialogo_activo = self
        if url_inicial:
            self.pagina_buscador.fijar_texto(url_inicial)
        wx.CallAfter(self.pagina_buscador.campo.SetFocus)
        paleta.pintar_ventana(self)
        recordar_lugar.poner(self, "descargas", self.Centre)

    # ── UI ───────────────────────────────────────────────────────────────────

    def _build_ui(self):
        panel = wx.Panel(self, name="PanelGestorDescargas")
        vs = wx.BoxSizer(wx.VERTICAL)
        self._banda = BandaDescargas(panel)
        vs.Add(self._banda, 0, wx.EXPAND)
        vs.AddSpacer(12)
        vs.Add(self._seccion_listas(panel), 1,
               wx.EXPAND | wx.LEFT | wx.RIGHT, formulario.BORDE_NOTEBOOK)
        vs.AddSpacer(12)
        vs.Add(self._seccion_botones(panel), 0,
               wx.EXPAND | wx.LEFT | wx.RIGHT, formulario.MARGEN)
        panel.SetSizer(vs)
        self._banda.mostrar(self.pagina_descargas._todas)

    def _seccion_listas(self, parent):
        self.pestanas = wx.Notebook(parent, name="PestanasDescargas")
        self.pagina_buscador = PaginaBuscador(
            self.pestanas, self.agregar_urls, paths.busquedas_recientes(),
            self._al_abrir_en_app, self._musica, opciones=self._opciones)
        self.pestanas.AddPage(self.pagina_buscador, _("Buscar en YouTube"))
        self.pagina_descargas = PaginaDescargas(
            self.pestanas, self._gestor, paths.historial_descargas(), self._preparar_opciones)
        self.pestanas.AddPage(self.pagina_descargas, _("Descargas"))
        enlazar_anuncio_de_pestana(self.pestanas)
        return self.pestanas

    def _seccion_botones(self, parent):
        fila = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_cerrar = wx.Button(parent, wx.ID_CANCEL, _("&Cerrar"),
                                    name="CerrarGestorDescargas")
        self.btn_cerrar.Bind(wx.EVT_BUTTON, self._on_cerrar)
        fila.AddStretchSpacer(1)
        fila.Add(self.btn_cerrar, 0, wx.BOTTOM, formulario.MARGEN)
        return fila

    # ── Callbacks de UI ──────────────────────────────────────────────────────

    def _opciones_actuales(self) -> dict:
        op = cfg.obtener_opciones_descarga()
        op.update(self.pagina_buscador.selector_formato.opciones())
        return op

    def _preparar_opciones(self) -> None:
        # Persistimos las opciones elegidas antes de encolar (así el Gestor
        # las ve). Si luego el usuario cambia el formato en medio, la nueva
        # descarga usará la nueva config.
        op = self._opciones_actuales()
        try:    cfg.guardar_opciones_descarga(op)
        except Exception as exc: logger.debug("guardar opciones: %s", exc)
        self._gestor.set_opciones(op)

    def agregar_urls(self, urls, formato=None, titulo=None) -> int:
        """Encola esos enlaces, avisa lo que pasó y devuelve cuántos fueron.

        Con un formato dado encola con ese formato sin mover lo elegido
        ni guardarlo. `titulo` es el del resultado, si es uno solo; el
        turno se mira antes de encolar.
        """
        pedidos = _pedidos_nuevos([u for u in (urls or []) if u], self)
        if not pedidos:
            return 0
        hay_turno = self._gestor.hay_turno()
        if formato:
            elegidas = self._opciones_actuales()
            transitorias = dict(elegidas)
            transitorias.update(transitorias_de(formato))
            self._gestor.set_opciones(transitorias)
            try:
                for url in pedidos:
                    self.pagina_descargas.agregar_enlace(url)
            finally:
                self._gestor.set_opciones(elegidas)
        else:
            self._preparar_opciones()
            for url in pedidos:
                self.pagina_descargas.agregar_enlace(url)
        anunciar_agregados(len(pedidos), titulo, hay_turno)
        return len(pedidos)

    def _al_abrir_en_app(self, url: str) -> None:
        # Conectar con el modal abierto no anda: primero se cierra.
        if self._musica is not None:
            self._musica.ceder_al_reproductor(url)
        callback = self._abrir_en_app
        self._on_cerrar(None)
        if callback is not None:
            wx.CallAfter(callback, url)

    def _on_refresco(self, _event=None) -> None:
        if not self or not self._alive or not self.pagina_descargas.lista:
            return
        self.pagina_descargas.refrescar()
        self._banda.mostrar(self.pagina_descargas._todas)

    def _on_cerrar(self, _event):
        self._alive = False
        self._soltar()
        if self.IsModal():
            self.EndModal(wx.ID_CANCEL)
        else:
            self.Destroy()

    def _al_destruir(self, event):
        # Al destruirse el cuadro, wx ya no lo reconoce como el mismo objeto.
        if not self or event.GetEventObject() is self:
            self._alive = False
            self._olvidar_dialogo()
        event.Skip()

    def _olvidar_dialogo(self) -> None:
        global _dialogo_activo
        if _dialogo_activo is self:
            _dialogo_activo = None

    def _soltar(self) -> None:
        try:
            self._temporizador.Stop()
        except Exception as error:
            logger.debug("no se pudo detener el temporizador: %s", error)
        self._olvidar_dialogo()


def abrir(parent, url_inicial=None, abrir_en_app=None, musica=None) -> bool:
    """Abre el gestor como modal y devuelve True si el usuario lo usó (siempre,
    salvo que falle la apertura). El diálogo persiste las opciones al cerrarse
    vía `cfg.guardar_opciones_descarga` desde los callbacks."""
    dlg = GestorDescargasDialog(parent, url_inicial=url_inicial,
                                abrir_en_app=abrir_en_app,
                                musica=musica)
    try:
        dlg.ShowModal()
    finally:
        dlg.Destroy()
    return True
