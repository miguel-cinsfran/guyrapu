# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Página Lectura del diálogo de Preferencias.

Por composición, no como mezcla: recibe en el constructor lo que necesita
del diálogo y expone `construir(parent)`, que devuelve el panel. Los controles
conservan nombre, rótulo, `name=` y orden; el diálogo los reexporta como
atributos propios para las pruebas.
"""

from __future__ import annotations

import wx

from guyrapu.core.idioma import N_, _
from guyrapu.translation import idiomas
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.ui.pagina_declarada import (
    ControlDeclarado, PaginaDeclarada, opciones_de)


# Filas de lectura de `_OPCIONES_SIMPLES` en `gui_preferencias`: misma tabla,
# mismo orden.
CONTROLES_LECTURA = (
    ControlDeclarado(
        "rb_formato", "lectura", "formato_prefijo",
        N_("Formato de lectura"), "grupo",
        opciones=(
            ("nombre_mensaje", N_("Nombre y mensaje")),
            ("mensaje_nombre", N_("Mensaje y después el nombre")),
            ("solo_mensaje", N_("Solo el mensaje")),
            ("solo_nombre", N_("Solo el nombre")),
        )),
    ControlDeclarado("chk_emojis", "texto", "limpiar_emojis",
                     N_("Omitir emo&jis en la lista y al leer"), "casilla"),
    ControlDeclarado("chk_urls", "texto", "eliminar_urls",
                     N_("Omitir e&nlaces al leer"), "casilla"),
    ControlDeclarado("sp_long", "texto", "max_longitud_mensaje",
                     N_("&Longitud máxima del mensaje (caracteres):"),
                     "contador",
                     nombre=N_("Longitud máxima del mensaje")),
    ControlDeclarado(
        "cho_lectura_recientes", "lectura", "recientes",
        N_("Leer los mensajes &recientes con:"), "desplegable",
        opciones=(("lector", N_("El lector de pantalla")),
                  ("voz", N_("La voz de la app")))),
    ControlDeclarado(
        "chk_lectura_atajos_globales", "lectura", "atajos_globales",
        N_("Usar atajos del chat en cual&quier aplicación"), "casilla"),
    ControlDeclarado("chk_traducir", "lectura", "traducir_chat",
                     N_("&Traducir chat"), "casilla"),
    ControlDeclarado(
        "cho_traducir_que", "lectura", "traducir_que",
        N_("Tra&ducir:"), "desplegable",
        opciones=(("voz_lista", N_("La voz y la lista")),
                  ("solo_voz", N_("Solo la voz")))),
    ControlDeclarado(
        "cho_traducir_idioma", "lectura", "traducir_idioma_original",
        N_("&Idioma original:"), "desplegable",
        opciones=(("completo", N_("Completo")),
                  ("abreviado", N_("Abreviado")),
                  ("no", N_("No decirlo")))),
    ControlDeclarado(
        "cho_traducir_destino", "lectura", "traducir_destino",
        N_("Traducir &al:"), "desplegable",
        opciones=idiomas.opciones),
)

OPCIONES_LECTURA = opciones_de(CONTROLES_LECTURA)


class PaginaLectura(PaginaDeclarada):
    """Página Lectura: qué leer de cada mensaje y hasta cuántos caracteres."""

    PANEL = "PagLectura"
    CONTROLES = CONTROLES_LECTURA

    def construir(self, parent):
        panel = super().construir(parent)
        self.chk_traducir.Bind(wx.EVT_CHECKBOX, self._al_cambiar_traduccion)
        return panel

    def _al_cambiar_traduccion(self, evento):
        evento.Skip()
        anunciar(_("Traducción del chat activada")
                 if self.chk_traducir.GetValue()
                 else _("Traducción del chat desactivada"))
