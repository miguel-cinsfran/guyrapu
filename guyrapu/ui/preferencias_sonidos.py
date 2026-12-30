# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Página Sonidos del diálogo de Preferencias.

Dueña de su lista de casillas y del conjunto inicial de silenciados. El tema
de sonido vive en `tema_de_sonido.TemaDeSonido`. El diálogo solo la construye
y le pide `guardar()`. Cada fila es un evento de `eventos_sonido.CATALOGO`
con su nombre llano y su familia; destildar lo calla al guardar, sin reiniciar.
"""

from __future__ import annotations

import configparser
from pathlib import Path

import wx

from guyrapu.core import archivos
from guyrapu.core import diagnostico
from guyrapu.core import paths
from guyrapu.core import sonidos_tema
from guyrapu.core.eventos_sonido import CATALOGO, FAMILIAS, NOMBRES
from guyrapu.core.idioma import N_, _
from guyrapu.core.sonidos_ini import con_silenciados, silenciados
from guyrapu.ui import formulario
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.lista_acciones import Accion, ListaConAcciones
from guyrapu.ui.preferencias_comun import crear_panel
from guyrapu.ui.tema import _T, _pintar
from guyrapu.ui.tema_de_sonido import TemaDeSonido
from guyrapu.voice import sound_player as _snd

logger = diagnostico.obtener_logger(__name__)

# Traductores: fila de la lista de sonidos sin eventos que mostrar.
VACIO = N_(
    "No hay sonidos. Aquí aparecen los avisos de la app con su familia. "
    "La app los carga al abrir Preferencias.")


def _leer_texto(ruta: Path) -> str:
    """Texto de sounds.ini o «» si no se puede leer."""
    try:
        return ruta.read_text(encoding="utf-8")
    except OSError as exc:
        logger.warning("Sonidos: no se pudo leer %s: %s", ruta, exc)
        return ""


def _ruta_evento(evento: str, tema: str) -> Path:
    """Archivo que suena para el botón: el override si lo hay, si no el
    del tema elegido, igual que `config.cargar_sonidos` cuando no calla."""
    ruta = paths.sounds_ini()
    parser = configparser.ConfigParser(interpolation=None)
    try:
        parser.read(ruta, encoding="utf-8")
    except configparser.Error as exc:
        logger.warning("Sonidos: sounds.ini roto: %s", exc)
    if parser.has_option("sonidos", evento):
        try:
            crudo = (parser.get("sonidos", evento) or "").strip()
        except configparser.Error:
            crudo = ""
        if crudo:
            candidata = Path(crudo)
            if not candidata.is_absolute():
                candidata = paths.carpeta_instalacion() / candidata
            return candidata
    return sonidos_tema.ruta_evento(
        paths.carpeta_sonidos() / "themes" / tema, evento)


class PaginaSonidos:
    """Tema de sonido y lista con casilla, oír el elegido y guardar."""

    def __init__(self):
        self._panel = None
        self._lista = None
        self._pieza = None
        self._btn_oir = None
        self._tema = TemaDeSonido()
        self._inicial = set()
        self._eventos_visibles = []

    @property
    def cho_tema(self):
        return self._tema.cho_tema

    def construir(self, libro) -> wx.ScrolledWindow:
        self._panel = crear_panel(libro, "PagSonidos")
        vs = wx.BoxSizer(wx.VERTICAL)
        self._tema.crear(self._panel, vs)
        rotulo = wx.StaticText(self._panel, label=_("&Sonidos:"))
        self._crear_lista(vs, rotulo)
        self._btn_oir = wx.Button(
            self._panel, label=_("&Reproducir sonido elegido"), name="OirSonido")
        self._btn_oir.SetBackgroundColour(_T.btn)
        self._btn_oir.SetForegroundColour(_T.btn_t)
        self._btn_oir.Bind(wx.EVT_BUTTON, self._on_oir)
        formulario.agregar_fila(vs, None, self._btn_oir, expandir=False)
        formulario.armar_pagina(self._panel, vs)
        self._cargar_filas()
        return self._panel

    def tema_cambiado(self) -> bool:
        """Si el combinado difiere del tema guardado en sounds.ini."""
        return self._tema.cambio()

    def _crear_lista(self, vs, rotulo):
        self._lista = wx.ListCtrl(
            self._panel, style=wx.LC_REPORT | wx.LC_SINGLE_SEL,
            name=_("Sonidos"))
        _pintar(self._lista, _T.field, _T.text)
        # Traductores: nombre accesible de la lista de sonidos.
        nombre_accesible(self._lista, _("Sonidos"))
        # Traductores: columna con el nombre de cada sonido.
        self._lista.InsertColumn(0, _("Sonido"), width=280)
        # Traductores: columna con la familia de cada sonido.
        self._lista.InsertColumn(1, _("Familia"), width=180)
        self._lista.EnableCheckBoxes(True)
        self._lista.Bind(wx.EVT_SIZE, self._on_tamanio_lista)
        # Traductores: acción del menú contextual de la lista de sonidos.
        etiqueta_oir = _("&Reproducir sonido")
        self._pieza = ListaConAcciones(self._lista, (
            Accion("oir", etiqueta_oir, self._on_oir),
        ), _(VACIO))
        formulario.agregar_lista(vs, rotulo, self._lista)

    def _on_tamanio_lista(self, event):
        # Las dos columnas se reparten el cliente: sin franja vacía a la
        # derecha cuando la ventana se agranda. El nombre lleva más ancho.
        ancho = self._lista.GetClientSize().width
        primera = ancho * 3 // 5
        self._lista.SetColumnWidth(0, primera)
        self._lista.SetColumnWidth(1, ancho - primera)
        event.Skip()

    def _cargar_filas(self):
        texto = _leer_texto(paths.sounds_ini())
        self._inicial = silenciados(texto)
        self._eventos_visibles = []
        nombres_familia = dict(FAMILIAS)
        filas = []
        for evento in CATALOGO:
            filas.append((_(NOMBRES[evento.clave]),
                          _(nombres_familia[evento.familia])))
            self._eventos_visibles.append(evento.clave)
        self._pieza.fijar(filas)
        for indice, evento in enumerate(CATALOGO):
            self._lista.CheckItem(indice, evento.clave not in self._inicial)

    def _marcados(self) -> set:
        """Eventos destildados, o sea callados, según la lista."""
        callados = set()
        for indice, evento in enumerate(self._eventos_visibles):
            if indice >= self._lista.GetItemCount():
                break
            if not self._lista.IsItemChecked(indice):
                callados.add(evento)
        return callados

    def _on_oir(self, _evento=None):
        indice = self._lista.GetFirstSelected()
        if indice < 0 or indice >= len(self._eventos_visibles):
            return
        try:
            _snd.reproducir_archivo(
                _ruta_evento(self._eventos_visibles[indice],
                             self._tema.elegido()))
        except Exception as exc:
            logger.warning("Sonidos: no se pudo oír: %s", exc)

    def guardar(self) -> bool:
        """Escribe el tema y los callados en sounds.ini y recarga una sola
        vez. Sin cambios no escribe. Un fallo de escritura se registra y
        devuelve False."""
        tema_cambio = self._tema.cambio()
        callados = self._marcados()
        callados_cambio = callados != self._inicial
        if not tema_cambio and not callados_cambio:
            return True
        ruta = paths.sounds_ini()
        if tema_cambio and not self._tema.guardar():
            return False
        if callados_cambio and not self._guardar_callados(ruta, callados):
            return False
        self._tema.recargar()
        self._inicial = callados
        return True

    def _guardar_callados(self, ruta, callados) -> bool:
        # Se lee después de escribir el tema, para que con_silenciados no lo
        # pise al reescribir el archivo entero.
        try:
            texto = ruta.read_text(encoding="utf-8")
        except OSError as exc:
            logger.warning("Sonidos: no se pudo leer %s: %s", ruta, exc)
            return False
        try:
            archivos.escribir_texto_atomico(
                ruta, con_silenciados(
                    texto, callados, self._eventos_visibles))
        except OSError as exc:
            logger.warning("Sonidos: no se pudo escribir %s: %s", ruta, exc)
            return False
        return True
