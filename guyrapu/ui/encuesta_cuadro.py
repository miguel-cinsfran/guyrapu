# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuadro que edita una encuesta guardada.

Recoge los datos y valida: no guarda. La colección y el disco los maneja la
página de encuestas.
"""

from __future__ import annotations

import wx

from guyrapu.core.idioma import N_, _
from guyrapu.interaction import destinos, encuestas, encuestas_guardadas
from guyrapu.interaction.opciones_guardadas import OpcionesGuardadas
from guyrapu.ui import formulario
from guyrapu.ui.cuadro_edicion import (CuadroEdicion, campo, casilla,
                                       eleccion, pedir)
from guyrapu.ui.preferencias_comun import fila_label

TITULO_AGREGAR = N_("Agregar encuesta")
TITULO_EDITAR = N_("Editar encuesta")

DURACIONES = (
    (30, N_("30 segundos")),
    (60, N_("1 minuto")),
    (120, N_("2 minutos")),
    (180, N_("3 minutos")),
    (300, N_("5 minutos")),
    (600, N_("10 minutos")),
    (900, N_("15 minutos")),
    (1800, N_("30 minutos")),
)

_ETIQUETAS_DE_DESTINO = {
    destinos.VIDEO: N_("Vídeo"),
    destinos.CHAT: N_("Chat de YouTube"),
    destinos.AMBOS: N_("Vídeo y chat de YouTube"),
}


class DialogoEncuesta(CuadroEdicion):
    """Pregunta, respuestas, duración, destino y estilo de una encuesta."""

    ajusta_con_fit = True

    def __init__(self, padre, datos):
        self._datos = datos or {}
        self._opciones = OpcionesGuardadas("encuesta")
        super().__init__(
            padre,
            _(TITULO_EDITAR if self._datos else TITULO_AGREGAR),
            "DialogoEncuesta", nombre_panel="PanelEncuesta")

    def _crear_controles(self):
        panel = self.panel
        vs = self.vertical
        rotulo = fila_label(panel, _("&Pregunta:"))
        self.txt_pregunta = campo(panel, _("&Pregunta:"))
        formulario.agregar_fila(vs, rotulo, self.txt_pregunta)
        rotulo = fila_label(panel, _("&Respuestas, una por línea:"))
        self.txt_respuestas = campo(
            panel, _("&Respuestas, una por línea:"),
            estilo=wx.TE_MULTILINE)
        self.txt_respuestas.SetMinSize((-1, 120))
        formulario.agregar_fila(vs, rotulo, self.txt_respuestas)
        rotulo = fila_label(panel, _("&Duración:"))
        self.cho_duracion = eleccion(
            panel, _("&Duración:"),
            [_(texto) for _segundos, texto in DURACIONES])
        formulario.agregar_fila(vs, rotulo, self.cho_duracion)
        rotulo = fila_label(panel, _("&Mostrar resultado en:"))
        self.cho_destino = eleccion(
            panel, _("&Mostrar resultado en:"),
            [_(_ETIQUETAS_DE_DESTINO[clave]) for clave in destinos.TODOS])
        formulario.agregar_fila(vs, rotulo, self.cho_destino)
        rotulo = fila_label(panel, _("&Estilo:"))
        self.cho_estilo = eleccion(
            panel, _("&Estilo:"), self._opciones.opciones_estilo())
        formulario.agregar_fila(vs, rotulo, self.cho_estilo)
        self.chk_avisar = casilla(
            panel,
            _("Avisar cuando quedan 10 segundos y cuando cambia &quién gana"))
        formulario.agregar_casillas(vs, (self.chk_avisar,))

    def _cargar(self):
        encuesta = encuestas_guardadas.normalizar(self._datos)
        self.txt_pregunta.SetValue(encuesta["pregunta"])
        self.txt_respuestas.SetValue("\n".join(encuesta["opciones"]))
        self.cho_duracion.SetSelection(
            next((indice for indice, (segundos, _texto) in enumerate(DURACIONES)
                  if segundos == encuesta["segundos"]), 2))
        self.cho_destino.SetSelection(
            next((indice for indice, clave in enumerate(destinos.TODOS)
                  if clave == encuesta["destino"]), 0))
        self.cho_estilo.SetSelection(self._opciones.indice_de_estilo(
            encuesta["estilo"] if self._datos else ""))
        self.chk_avisar.SetValue(encuesta["avisar"])

    def _datos_de_campos(self):
        return {
            "pregunta": self.txt_pregunta.GetValue(),
            "opciones": [linea.strip() for linea in
                         self.txt_respuestas.GetValue().splitlines()
                         if linea.strip()],
            "segundos": DURACIONES[self.cho_duracion.GetSelection()][0],
            "destino": destinos.TODOS[self.cho_destino.GetSelection()],
            "estilo": self._opciones.clave_de_estilo(
                self.cho_estilo.GetSelection()),
            "avisar": self.chk_avisar.GetValue(),
        }

    def _error(self):
        datos = self._datos_de_campos()
        error = encuestas.validar_encuesta(
            datos["pregunta"], datos["opciones"])
        if not error:
            return None
        return error, self._campo_del_error(datos)

    def _campo_del_error(self, datos):
        if not (datos["pregunta"] or "").strip():
            return self.txt_pregunta
        return self.txt_respuestas

    def datos(self) -> dict:
        """La encuesta tal como se guarda."""
        return self._datos_de_campos()


def abrir(padre, datos=None):
    """Abre el cuadro y devuelve los datos de la encuesta, o None."""
    return pedir(DialogoEncuesta(padre, datos or {}))
