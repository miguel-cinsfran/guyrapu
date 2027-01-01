# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuadro que edita un disparador.

Recoge los datos y valida: no guarda. La colección y el disco los maneja la
ventana de disparadores.
"""

from __future__ import annotations

import wx

from guyrapu.core.idioma import N_, _
from guyrapu.interaction import (
    comandos, destinos, disparadores, disparadores_guardados)
from guyrapu.interaction.opciones_guardadas import OpcionesGuardadas
from guyrapu.ui import formulario, seccion_contenido
from guyrapu.ui.accesibilidad import ContadorAccesible, nombre_accesible
from guyrapu.ui.cuadro_edicion import (CuadroEdicion, campo, casilla,
                                       contador, eleccion, pedir)
from guyrapu.ui.preferencias_comun import fila_label

TITULO_AGREGAR = N_("Agregar alerta")
TITULO_EDITAR = N_("Editar alerta")
AYUDA_TARJETA = N_(
    "Puedes usar {usuario}, {cantidad}, {regalo}, {texto} y {contador}.")
AYUDA_REGALO = N_("Déjalo vacío para cualquier regalo.")


def _eventos():
    return [_(disparadores.NOMBRES_EVENTOS[clave])
            for clave in disparadores.EVENTOS_DE_ALERTA]


def _permisos():
    return [_("Todos"), _("Solo moderadores"), _("Una lista de nombres")]


def _destinos():
    return [_("Vídeo"), _("Chat"), _("Chat y vídeo")]


def _numero(valor) -> str:
    numero = float(valor)
    if numero.is_integer():
        return str(int(numero))
    return f"{numero:g}"


class DialogoDisparador(CuadroEdicion):
    """Cuándo, qué, aspecto, permiso y esperas de un disparador."""

    ajusta_con_fit = True

    def __init__(self, padre, datos, otros):
        self._datos = datos or {}
        self._otros = [disparadores_guardados.a_disparador(otro)
                       for otro in otros]
        self._opciones = OpcionesGuardadas("disparador")
        super().__init__(
            padre,
            _(TITULO_EDITAR if self._datos else TITULO_AGREGAR),
            "DialogoDisparador", nombre_panel="PanelDisparador")

    def _crear_controles(self):
        panel = self.panel
        izquierda = wx.BoxSizer(wx.VERTICAL)
        derecha = wx.BoxSizer(wx.VERTICAL)
        self._crear_cuando(panel, izquierda)
        self._crear_contenido(panel, derecha)
        formulario.columnas(self.vertical, izquierda, derecha)
        self._crear_alcance(panel, self.vertical)
        self._crear_aviso(panel, self.vertical)

    def _crear_botones(self):
        super()._crear_botones()
        self._nombrar_etiquetas(self.panel)

    def _nombrar_etiquetas(self, panel):
        # NVDA omite un texto estático del texto del diálogo cuando el control
        # siguiente se nombra igual. Sin esto lee todos los rótulos seguidos.
        hijos = list(panel.GetChildren())
        for indice, hijo in enumerate(hijos[:-1]):
            if (isinstance(hijo, wx.StaticText)
                    and not formulario.es_titulo_de_seccion(hijo)
                    and not isinstance(hijos[indice + 1],
                                       (wx.Button, wx.StaticText))):
                # El foco de un contador es su edición interna, que NVDA
                # nombra con el rótulo y sus dos puntos: debe seguir igual.
                if isinstance(hijos[indice + 1], ContadorAccesible):
                    continue
                nombre_accesible(hijo, hijos[indice + 1].GetName())

    def _crear_cuando(self, panel, columna):
        vs = formulario.agregar_seccion(
            columna, panel, _(formulario.SECCION_CUANDO))
        rotulo = fila_label(panel, _("&Nombre:"))
        self.txt_nombre = campo(panel, _("&Nombre:"))
        formulario.agregar_fila(vs, rotulo, self.txt_nombre)
        rotulo = fila_label(panel, _("E&vento:"))
        self.cho_evento = eleccion(panel, _("E&vento:"), _eventos())
        rotulo_minimo = fila_label(panel, _("Cantidad mín&ima:"))
        self.txt_minimo = campo(panel, _("Cantidad mín&ima:"))
        formulario.agregar_par(
            vs, (rotulo, self.cho_evento, False),
            (rotulo_minimo, self.txt_minimo, False))
        rotulo = fila_label(panel, _("Nom&bre del regalo:"))
        self.txt_regalo = campo(
            panel, _("Nom&bre del regalo:"),
            ayuda=_("Déjalo vacío para cualquier regalo. Escribe el nombre "
                    "tal como lo lee Guyrapu."))
        formulario.agregar_fila(vs, rotulo, self.txt_regalo)
        nota = wx.StaticText(panel, label=_(AYUDA_REGALO))
        formulario.agregar_nota(vs, nota)

    def _crear_contenido(self, panel, columna):
        self._contenido = seccion_contenido.SeccionContenido(
            panel, columna,
            ("texto", "mostrar_en", "medio", "segundos", "estilo"),
            ayuda=_(AYUDA_TARJETA), nota=_(AYUDA_TARJETA),
            destinos=_destinos(),
            medios=self._opciones.nombres_medios(),
            estilos=self._opciones.opciones_estilo())
        self.txt_tarjeta = self._contenido.txt_texto
        self.cho_destino = self._contenido.cho_destino
        self.cho_medio = self._contenido.cho_medio
        self.sp_segundos = self._contenido.sp_segundos
        self.cho_estilo = self._contenido.cho_estilo

    def _crear_alcance(self, panel, columna):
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

    def _crear_aviso(self, panel, columna):
        self.chk_avisar = casilla(
            panel, _("Avisar cuando se m&uestra en el vídeo"))
        formulario.agregar_casillas(columna, (self.chk_avisar,))

    def _cargar(self):
        disparador = disparadores_guardados.a_disparador(self._datos)
        self._activo = disparador.activo
        self.txt_nombre.SetValue(disparador.nombre)
        self._elegir_evento(disparador.evento)
        self.txt_minimo.SetValue(
            "" if disparador.minimo is None
            else _numero(disparador.minimo))
        self.txt_regalo.SetValue(disparador.regalo)
        self._contenido.poner({
            "texto": disparador.tarjeta,
            "mostrar_en": destinos.TODOS.index(disparador.destino),
            "medio": disparador.medio,
            "segundos": disparador.segundos,
            "estilo": self._opciones.indice_de_estilo(
                disparador.estilo if self._datos else ""),
        })
        self.cho_permiso.SetSelection(
            comandos.PERMISOS.index(disparador.permiso))
        self.txt_nombres.SetValue(", ".join(disparador.nombres))
        self.sp_espera.SetValue(int(disparador.espera_general))
        self.sp_persona.SetValue(int(disparador.espera_persona))
        self.chk_avisar.SetValue(disparador.avisar)

    def _elegir_evento(self, clave):
        try:
            indice = disparadores.EVENTOS_DE_ALERTA.index(clave)
        except ValueError:
            indice = 0
        self.cho_evento.SetSelection(indice)

    def _minimo_de_campo(self):
        texto = self.txt_minimo.GetValue().strip()
        if not texto:
            return None
        try:
            return float(texto.replace(",", "."))
        except ValueError:
            return None

    def _medio_elegido(self):
        return self._opciones.nombre_de_medio(self.cho_medio.GetSelection())

    def _disparador_de_campos(self):
        evento = disparadores.EVENTOS_DE_ALERTA[
            self.cho_evento.GetSelection()]
        return disparadores.Disparador(
            nombre=self.txt_nombre.GetValue(),
            cuando="evento",
            evento=evento,
            minimo=self._minimo_de_campo(),
            regalo=(self.txt_regalo.GetValue().strip()
                    if evento == "superchat" else ""),
            medio=self._medio_elegido(),
            destino=destinos.TODOS[self.cho_destino.GetSelection()],
            tarjeta=self.txt_tarjeta.GetValue(),
            estilo=self._opciones.clave_de_estilo(
                self.cho_estilo.GetSelection()),
            segundos=self.sp_segundos.GetValue(),
            permiso=comandos.PERMISOS[self.cho_permiso.GetSelection()],
            nombres=comandos.separar_nombres(self.txt_nombres.GetValue()),
            espera_general=float(self.sp_espera.GetValue()),
            espera_persona=float(self.sp_persona.GetValue()),
            activo=self._activo,
            avisar=self.chk_avisar.GetValue(),
        )

    def _error(self):
        disparador = self._disparador_de_campos()
        error = disparadores.validar(disparador, self._otros)
        if not error:
            return None
        return error, self._campo_del_error(disparador)

    def _campo_del_error(self, disparador):
        campos = {
            "nombre": self.txt_nombre,
            "evento": self.cho_evento,
            "minimo": self.txt_minimo,
            "tarjeta": self.txt_tarjeta,
        }
        campo, _mensaje = disparadores.error_y_campo(
            disparador, self._otros)
        return campos.get(campo, self.txt_nombre)

    def datos(self) -> dict:
        """El disparador tal como se guarda."""
        return disparadores_guardados.desde_disparador(
            self._disparador_de_campos())


def abrir(padre, datos=None, otros=()):
    """Abre el cuadro y devuelve los datos del disparador, o None."""
    return pedir(DialogoDisparador(padre, datos or {}, otros))
