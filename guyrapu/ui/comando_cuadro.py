# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuadro que edita un comando del chat.

Recoge los datos y valida: no guarda. La colección y el disco los maneja la
ventana de comandos del chat.
"""

from __future__ import annotations

import re

import wx

from guyrapu.core.idioma import N_, _
from guyrapu.interaction import comandos
from guyrapu.interaction import comandos_guardados, destinos
from guyrapu.interaction.opciones_guardadas import OpcionesGuardadas
from guyrapu.interaction.texto import normalizar
from guyrapu.ui import formulario, seccion_contenido
from guyrapu.ui.cuadro_edicion import (CuadroEdicion, campo, casilla,
                                       contador, eleccion, pedir)
from guyrapu.ui.preferencias_comun import fila_label

TITULO_AGREGAR = N_("Agregar comando")
TITULO_EDITAR = N_("Editar comando")
AYUDA_ALIAS = N_("Separa los alias con comas.")
_VARIABLE_RE = re.compile(r"\{([^{}]*)\}")


def _destinos():
    return [_("Vídeo"), _("Chat"), _("Chat y vídeo")]


def _permisos():
    return [_("Todos"), _("Solo moderadores"), _("Una lista de nombres"),
            _("Solo con el atajo")]


def _ubicaciones():
    return [_("Al principio del mensaje"),
            _("En cualquier parte del mensaje")]


def _atajos():
    return [_("Ninguno")] + [
        _("Ctrl+Alt+Mayús+{n}").format(n=numero) for numero in range(1, 10)]


def _nombre_invalido(nombre: str) -> bool:
    limpio = normalizar(nombre)
    return not limpio or limpio.isdecimal() or len(limpio.split()) > 1


class DialogoComando(CuadroEdicion):
    """Campos, respuesta, destino, permiso, esperas y aspecto de un comando."""

    ajusta_con_fit = True

    def __init__(self, padre, datos, otros):
        self._datos = datos or {}
        self._especial = comandos_guardados.a_comando(self._datos).especial
        self._otros = [comandos_guardados.a_comando(otro) for otro in otros]
        self._opciones = OpcionesGuardadas("comando")
        super().__init__(
            padre,
            _(TITULO_EDITAR if self._datos else TITULO_AGREGAR),
            "DialogoComando", nombre_panel="PanelComando")

    def _crear_controles(self):
        panel = self.panel
        izquierda = wx.BoxSizer(wx.VERTICAL)
        derecha = wx.BoxSizer(wx.VERTICAL)
        self._crear_activacion(panel, izquierda)
        self._crear_contenido(panel, derecha)
        formulario.columnas(self.vertical, izquierda, derecha)
        self._crear_permiso_espera(panel, self.vertical)
        formulario.agregar_casillas(
            self.vertical, self._crear_casillas(panel),
            entre_columnas=formulario.ENTRE_COLUMNAS_DE_CUADRO)

    def _crear_activacion(self, panel, columna):
        vs = formulario.agregar_seccion(
            columna, panel, _(formulario.SECCION_CUANDO))
        rotulo_palabra = fila_label(panel, _("Pala&bra:"))
        self.txt_palabra = campo(panel, _("Pala&bra:"))
        rotulo_alias = fila_label(panel, _("A&lias:"))
        self.txt_alias = campo(
            panel, _("A&lias:"), ayuda=_(AYUDA_ALIAS))
        formulario.agregar_par(
            vs, (rotulo_palabra, self.txt_palabra, False),
            (rotulo_alias, self.txt_alias, False))
        nota = wx.StaticText(panel, label=_(AYUDA_ALIAS))
        formulario.agregar_nota(vs, nota)
        self._crear_ubicacion(panel, vs)
        self._crear_atajo(panel, vs)

    def _crear_permiso_espera(self, panel, columna):
        vs = formulario.agregar_seccion(
            columna, panel, _(formulario.SECCION_ALCANCE))
        rotulo_permiso = fila_label(panel, _("Pe&rmiso:"))
        self.cho_permiso = eleccion(
            panel, _("Pe&rmiso:"), _permisos())
        rotulo_nombres = fila_label(panel, _("Nombres &permitidos:"))
        self.txt_nombres = campo(panel, _("Nombres &permitidos:"))
        rotulo_uno = fila_label(panel, _("Espera &general (segundos):"))
        self.sp_espera = contador(
            panel, _("Espera &general (segundos):"), 0, 3600, 5)
        rotulo_dos = fila_label(panel, _("Espera por pers&ona (segundos):"))
        self.sp_persona = contador(
            panel, _("Espera por pers&ona (segundos):"), 0, 3600, 30)
        formulario.agregar_cuarteto(
            vs, (rotulo_permiso, self.cho_permiso, False),
            (rotulo_nombres, self.txt_nombres, False),
            (rotulo_uno, self.sp_espera, True),
            (rotulo_dos, self.sp_persona, True))

    def _crear_contenido(self, panel, vs):
        self._contenido = seccion_contenido.SeccionContenido(
            panel, vs, ("texto", "mostrar_en", "medio", "segundos", "estilo"),
            nota=_(comandos.ayuda_de(self._especial)),
            destinos=_destinos(), medios=self._opciones.nombres_medios(),
            estilos=self._opciones.opciones_estilo())
        self.txt_respuesta = self._contenido.txt_texto
        self.cho_destino = self._contenido.cho_destino
        self.cho_medio = self._contenido.cho_medio
        self.sp_segundos = self._contenido.sp_segundos
        self.cho_estilo = self._contenido.cho_estilo
        self.ayuda = self._contenido.nota

    def _crear_ubicacion(self, panel, vs):
        rotulo = fila_label(panel, _("&Ubicación:"))
        self.cho_ubicacion = eleccion(
            panel, _("&Ubicación:"), _ubicaciones())
        formulario.agregar_fila(vs, rotulo, self.cho_ubicacion)

    def _crear_atajo(self, panel, vs):
        rotulo = fila_label(panel, _("Ata&jo:"))
        self.cho_atajo = eleccion(panel, _("Ata&jo:"), _atajos())
        formulario.agregar_fila(vs, rotulo, self.cho_atajo)

    def _medio_elegido(self):
        return self._opciones.nombre_de_medio(self.cho_medio.GetSelection())

    def _crear_casillas(self, panel):
        self.chk_activo = casilla(panel, _("Acti&vado"))
        self.chk_en_lista = casilla(
            panel, _("Mostrar en la l&ista de comandos"))
        return self.chk_activo, self.chk_en_lista

    def _cargar(self):
        comando = comandos_guardados.a_comando(self._datos)
        self.txt_palabra.SetValue(comando.nombre)
        self.txt_alias.SetValue(", ".join(comando.alias))
        self._contenido.poner({
            "texto": comando.respuesta,
            "mostrar_en": destinos.TODOS.index(comando.destino),
            "medio": comando.medio,
            "segundos": comando.segundos,
            "estilo": self._opciones.indice_de_estilo(
                comando.estilo if self._datos else ""),
        })
        self.cho_permiso.SetSelection(comandos.PERMISOS.index(comando.permiso))
        self.txt_nombres.SetValue(", ".join(comando.nombres))
        self.cho_ubicacion.SetSelection(
            comandos.UBICACIONES.index(comando.ubicacion))
        self.cho_atajo.SetSelection(comando.atajo)
        self.sp_espera.SetValue(int(comando.espera_general))
        self.sp_persona.SetValue(int(comando.espera_persona))
        self.chk_activo.SetValue(comando.activo)
        self.chk_en_lista.SetValue(comando.en_lista)
        if self._especial:
            self.chk_en_lista.Hide()

    def _comando_de_campos(self):
        return comandos.Comando(
            nombre=self.txt_palabra.GetValue(),
            alias=comandos.separar_alias(self.txt_alias.GetValue()),
            respuesta=self.txt_respuesta.GetValue(),
            medio=self._medio_elegido(),
            destino=destinos.TODOS[self.cho_destino.GetSelection()],
            permiso=comandos.PERMISOS[self.cho_permiso.GetSelection()],
            nombres=comandos.separar_nombres(self.txt_nombres.GetValue()),
            ubicacion=comandos.UBICACIONES[self.cho_ubicacion.GetSelection()],
            atajo=self.cho_atajo.GetSelection(),
            espera_general=float(self.sp_espera.GetValue()),
            espera_persona=float(self.sp_persona.GetValue()),
            activo=self.chk_activo.GetValue(),
            estilo=self._opciones.clave_de_estilo(
                self.cho_estilo.GetSelection()),
            segundos=self.sp_segundos.GetValue(),
            especial=self._especial,
            en_lista=self.chk_en_lista.GetValue(),
        )

    def _error(self):
        comando = self._comando_de_campos()
        error = comandos.validar(comando, self._otros)
        if not error:
            return None
        return error, self._campo_del_error(comando)

    def _campo_del_error(self, comando):
        if _nombre_invalido(comando.nombre):
            return self.txt_palabra
        if any(_nombre_invalido(alias) for alias in comando.alias):
            return self.txt_alias
        ajenos = {normalizar(nombre) for otro in self._otros
                  for nombre in (otro.nombre, *otro.alias)}
        if normalizar(comando.nombre) in ajenos:
            return self.txt_palabra
        if any(normalizar(alias) in ajenos for alias in comando.alias):
            return self.txt_alias
        if (comando.atajo and any(otro.activo and otro.atajo == comando.atajo
                                  for otro in self._otros)):
            return self.cho_atajo
        if comando.permiso == "solo_atajo" and not comando.atajo:
            return self.cho_atajo
        respuesta = comando.respuesta or ""
        permitidas = comandos.variables_de(comando.especial)
        desconocida = any(variable not in permitidas
                          for variable in _VARIABLE_RE.findall(respuesta))
        if (not respuesta.strip() or desconocida
                or (destinos.va_al_chat(comando.destino)
                    and len(respuesta) > comandos.MAXIMO_CHAT)):
            return self.txt_respuesta
        return self.txt_nombres

    def datos(self) -> dict:
        """El comando tal como se guarda."""
        return comandos_guardados.desde_comando(self._comando_de_campos())


def abrir(padre, datos=None, otros=()):
    """Abre el cuadro y devuelve los datos del comando, o None."""
    return pedir(DialogoComando(padre, datos or {}, otros))
