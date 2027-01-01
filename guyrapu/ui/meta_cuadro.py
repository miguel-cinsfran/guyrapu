# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuadro que edita una meta.

Recoge los datos y valida: no guarda. La colección y el disco los maneja la
ventana de metas.
"""

from __future__ import annotations

from guyrapu.core.idioma import N_, _
from guyrapu.interaction import metas
from guyrapu.interaction import metas_guardadas
from guyrapu.interaction.opciones_guardadas import OpcionesGuardadas
from guyrapu.interaction.texto import normalizar
from guyrapu.ui import formulario
from guyrapu.ui.cuadro_edicion import (CuadroEdicion, campo, casilla,
                                       contador, eleccion, pedir)
from guyrapu.ui.preferencias_comun import fila_label

TITULO_AGREGAR = N_("Agregar meta")
TITULO_EDITAR = N_("Editar meta")
OBJETIVO_MAXIMO = 1000000


def _que_cuenta():
    return [_(metas.NOMBRES_QUE_CUENTA[clave]) for clave in metas.QUE_CUENTA]


class DialogoMeta(CuadroEdicion):
    """Nombre, qué cuenta, objetivo, estilo y festejo de una meta."""

    ajusta_con_fit = True

    def __init__(self, padre, datos, otros):
        self._datos = datos or {}
        self._otros = [metas_guardadas.a_meta(otro) for otro in otros]
        self._opciones = OpcionesGuardadas("meta")
        super().__init__(
            padre,
            _(TITULO_EDITAR if self._datos else TITULO_AGREGAR),
            "DialogoMeta", nombre_panel="PanelMeta")

    def _crear_controles(self):
        panel = self.panel
        vs = self.vertical
        rotulo = fila_label(panel, _("&Nombre:"))
        self.txt_nombre = campo(panel, _("&Nombre:"))
        formulario.agregar_fila(vs, rotulo, self.txt_nombre)
        rotulo = fila_label(panel, _("&Tipo:"))
        self.cho_que_cuenta = eleccion(panel, _("&Tipo:"), _que_cuenta())
        rotulo_objetivo = fila_label(panel, _("&Objetivo:"))
        self.sp_objetivo = contador(
            panel, _("&Objetivo:"), 0, OBJETIVO_MAXIMO, 1)
        formulario.agregar_par(
            vs, (rotulo, self.cho_que_cuenta, False),
            (rotulo_objetivo, self.sp_objetivo, True))
        rotulo = fila_label(panel, _("Esti&lo:"))
        self.cho_estilo = eleccion(
            panel, _("Esti&lo:"), self._opciones.opciones_estilo())
        rotulo_festejo = fila_label(panel, _("&Festejo:"))
        self.cho_festejo = eleccion(
            panel, _("&Festejo:"),
            [_("Ninguno")] + self._opciones.nombres_medios())
        formulario.agregar_par(
            vs, (rotulo, self.cho_estilo, False),
            (rotulo_festejo, self.cho_festejo, False))
        self.chk_en_video = casilla(
            panel, _("Mostrar a&vance en el vídeo"))
        self.chk_avisar = casilla(
            panel, _("Avisar a la mitad y cerca del o&bjetivo"))
        formulario.agregar_casillas(vs, (self.chk_en_video,))
        formulario.agregar_casillas(vs, (self.chk_avisar,))

    def _cargar(self):
        meta = metas_guardadas.a_meta(self._datos)
        self._activa = meta.activa
        self.txt_nombre.SetValue(meta.nombre)
        self.cho_que_cuenta.SetSelection(
            metas.QUE_CUENTA.index(meta.que_cuenta))
        self.sp_objetivo.SetValue(meta.objetivo)
        self.cho_festejo.SetSelection(
            self._opciones.indice_de_medio(meta.festejo))
        self.cho_estilo.SetSelection(self._opciones.indice_de_estilo(
            meta.estilo if self._datos else ""))
        self.chk_en_video.SetValue(meta.en_video)
        self.chk_avisar.SetValue(meta.avisar)

    def _festejo_elegido(self):
        return self._opciones.nombre_de_medio(
            self.cho_festejo.GetSelection())

    def _meta_de_campos(self):
        return metas.Meta(
            nombre=self.txt_nombre.GetValue(),
            que_cuenta=metas.QUE_CUENTA[self.cho_que_cuenta.GetSelection()],
            objetivo=self.sp_objetivo.GetValue(),
            estilo=self._opciones.clave_de_estilo(
                self.cho_estilo.GetSelection()),
            festejo=self._festejo_elegido(),
            activa=self._activa,
            en_video=self.chk_en_video.GetValue(),
            avisar=self.chk_avisar.GetValue(),
        )

    def _error(self):
        meta = self._meta_de_campos()
        error = metas.validar(meta, self._otros)
        if not error:
            return None
        return error, self._campo_del_error(meta)

    def _campo_del_error(self, meta):
        if not normalizar(meta.nombre):
            return self.txt_nombre
        if any(normalizar(otra.nombre) == normalizar(meta.nombre)
               for otra in self._otros):
            return self.txt_nombre
        if (isinstance(meta.objetivo, bool)
                or not isinstance(meta.objetivo, int)
                or meta.objetivo <= 0):
            return self.sp_objetivo
        return self.txt_nombre

    def datos(self) -> dict:
        """La meta tal como se guarda."""
        return metas_guardadas.desde_meta(self._meta_de_campos())


def abrir(padre, datos=None, otros=()):
    """Abre el cuadro y devuelve los datos de la meta, o None."""
    return pedir(DialogoMeta(padre, datos or {}, otros))
