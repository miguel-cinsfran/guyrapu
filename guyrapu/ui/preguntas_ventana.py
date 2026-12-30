# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La cola de preguntas del público y sus acciones.

El panel vive en la ventana Interacción. Se pone al día solo cuando la cola
cambia, aunque el aviso venga del hilo de la captura.
"""

from __future__ import annotations

import wx

from guyrapu.core import plataformas
from guyrapu.core.idioma import N_, _
from guyrapu.ui import confirmar, fila_interaccion, preguntas_en_vivo
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.ui.lista_acciones import Accion
from guyrapu.ui.panel_de_lista import PanelDeLista

VACIO = N_(
    "No hay preguntas. El público las hace con el comando pregunta y el texto.")


def fila(pregunta):
    """Autor, plataforma y texto de una pregunta, en ese orden."""
    return _("{autor}, {plataforma}: {texto}").format(
        autor=pregunta.autor,
        plataforma=plataformas.nombre(pregunta.plataforma)
        or pregunta.plataforma,
        texto=pregunta.texto)


class PanelPreguntas(PanelDeLista):
    """La cola de preguntas con sus botones y sus acciones."""

    NOMBRE_PANEL = "PanelPreguntas"
    ROTULO = N_("&Preguntas:")
    NOMBRE_LISTA = "ListaPreguntas"
    NOMBRE_ACCESIBLE = N_("Preguntas del público")
    VACIO = VACIO
    BOTONES = ("mostrar", "responder", "vaciar")

    def __init__(self, padre, frame):
        super().__init__(padre)
        self._frame = frame
        self._preguntas = preguntas_en_vivo.pendientes(frame)
        self._vivo = True
        self.crear_controles()
        preguntas_en_vivo.suscribir(frame, self._al_cambiar)
        self.Bind(wx.EVT_WINDOW_DESTROY, self._al_destruir)

    def _armar_acciones(self):
        return (
            Accion("mostrar", _("&Mostrar en el vídeo"), self._mostrar,
                   tecla="intro", motivo=self._motivo_video),
            Accion("responder", _("Marcar como &respondida"), self._responder),
            Accion("eliminar", _("E&liminar"), self._eliminar,
                   tecla="suprimir"),
            Accion("vaciar", _("&Vaciar cola"), self._vaciar,
                   necesita_elemento=False),
        )

    def _textos(self):
        return [fila(pregunta) for pregunta in self._preguntas]

    def _fila_dibujada(self, indice):
        if not 0 <= indice < len(self._preguntas):
            return None
        return fila_interaccion.pregunta(self._preguntas[indice])

    def _elegida(self):
        indice = self.lista_acciones.indice()
        if indice is None:
            return None
        return self._preguntas[indice]

    def _al_cambiar(self):
        if not self._vivo:
            return
        try:
            wx.CallAfter(self._poner_al_dia)
        except RuntimeError:
            pass

    def _poner_al_dia(self):
        if not self._vivo:
            return
        elegida = self._elegida()
        self._preguntas = preguntas_en_vivo.pendientes(self._frame)
        self.lista_acciones.poner_al_dia(
            [pregunta.id for pregunta in self._preguntas],
            self._textos(),
            None if elegida is None else elegida.id)

    def _al_destruir(self, evento):
        self._vivo = False
        preguntas_en_vivo.desuscribir(self._frame, self._al_cambiar)
        evento.Skip()

    def _motivo_video(self):
        from guyrapu.interaction import destinos
        from guyrapu.ui import gui_envio_chat
        if destinos.VIDEO in gui_envio_chat.destinos_disponibles(self._frame):
            return ""
        return _("Sin conexión con OBS")

    def _mostrar(self):
        pregunta = self._elegida()
        if pregunta is None:
            return
        if preguntas_en_vivo.mostrar(self._frame, pregunta.id):
            anunciar(_("Pregunta en el vídeo"))

    def _responder(self):
        pregunta = self._elegida()
        if pregunta is None:
            return
        if preguntas_en_vivo.responder(self._frame, pregunta.id):
            anunciar(_("Pregunta respondida"))

    def _eliminar(self):
        pregunta = self._elegida()
        if pregunta is None:
            return
        if preguntas_en_vivo.descartar(self._frame, pregunta.id):
            anunciar(_("Pregunta eliminada"))

    def _vaciar(self):
        if not confirmar.preguntar(
                self,
                _("¿Quieres vaciar la cola de preguntas?"),
                _("Vaciar cola de preguntas"), _("&Vaciar"), _("&Cancelar"),
                predeterminado_si=False, peligro=True):
            return
        preguntas_en_vivo.vaciar(self._frame)
        anunciar(_("Cola de preguntas vaciada"))
