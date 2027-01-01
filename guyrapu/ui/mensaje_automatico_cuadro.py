# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuadro que edita un mensaje automático.

Recoge los datos y valida: no guarda. La colección y el disco los maneja la
ventana de mensajes automáticos.
"""

from __future__ import annotations

from guyrapu.core.idioma import N_, _
from guyrapu.capture import programados
from guyrapu.interaction import destinos
from guyrapu.interaction.opciones_guardadas import OpcionesGuardadas
from guyrapu.ui import formulario, seccion_contenido
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.ui.cuadro_edicion import (CuadroEdicion, campo, casilla,
                                       contador, pedir)
from guyrapu.ui.preferencias_comun import fila_label

TITULO_AGREGAR = N_("Agregar mensaje automático")
TITULO_EDITAR = N_("Editar mensaje automático")

_DESTINOS = (destinos.CHAT, destinos.VIDEO, destinos.AMBOS)


def _destinos():
    return [_("Chat"), _("Vídeo"), _("Chat y vídeo")]


class DialogoMensaje(CuadroEdicion):
    """Nombre, texto, destino, estilo, tiempos y actividad de un mensaje."""

    ajusta_con_fit = True

    def __init__(self, padre, mensaje, otros):
        self._datos = mensaje or {}
        self._otros = list(otros)
        self._opciones = OpcionesGuardadas("mensaje")
        super().__init__(
            padre,
            _(TITULO_EDITAR if self._datos else TITULO_AGREGAR),
            "DialogoMensajeAutomatico",
            nombre_panel="PanelMensajeAutomatico")

    def _crear_controles(self):
        panel = self.panel
        vs = self.vertical
        rotulo = fila_label(panel, _("&Nombre:"))
        self.txt_nombre = campo(
            panel, _("&Nombre:"), nombre=_("Nombre del mensaje"))
        formulario.agregar_fila(vs, rotulo, self.txt_nombre)
        self._crear_contenido(panel, vs)
        frecuencia = formulario.agregar_seccion(vs, panel, _("Frecuencia"))
        rotulo_uno = fila_label(panel, _("Intervalo m&ínimo, en minutos:"))
        self.sp_min = contador(
            panel, _("Intervalo m&ínimo, en minutos:"), 5, 240, 10)
        rotulo_dos = fila_label(panel, _("Intervalo má&ximo, en minutos:"))
        self.sp_max = contador(
            panel, _("Intervalo má&ximo, en minutos:"), 5, 240, 10)
        formulario.agregar_par(
            frecuencia, (rotulo_uno, self.sp_min, True),
            (rotulo_dos, self.sp_max, True))
        rotulo = fila_label(panel, _("Mensajes del c&hat entre uno y otro:"))
        self.sp_entre = contador(
            panel, _("Mensajes del c&hat entre uno y otro:"), 0, 100, 0)
        formulario.agregar_fila(
            frecuencia, rotulo, self.sp_entre, numerico=True)
        self.chk_activo = casilla(panel, _("Acti&vado"))
        formulario.agregar_casillas(vs, (self.chk_activo,))

    def _crear_contenido(self, panel, vs):
        self._contenido = seccion_contenido.SeccionContenido(
            panel, vs,
            ("texto", "mostrar_en", "medio", "segundos", "estilo"),
            destinos=_destinos(), medios=self._opciones.nombres_medios(),
            estilos=self._opciones.opciones_estilo(), segundos=10)
        self.txt_texto = self._contenido.txt_texto
        self.cho_destino = self._contenido.cho_destino
        self.cho_medio = self._contenido.cho_medio
        self.sp_segundos = self._contenido.sp_segundos
        self.cho_estilo = self._contenido.cho_estilo
        self.txt_texto.SetMaxLength(programados.MAX_CARACTERES)

    def _medio_elegido(self):
        return self._opciones.nombre_de_medio(self.cho_medio.GetSelection())

    def _cargar(self):
        mensaje = self._datos
        self.txt_nombre.SetValue(mensaje.get("nombre", ""))
        self._contenido.poner({
            "texto": mensaje.get("texto", ""),
            "mostrar_en": _DESTINOS.index(mensaje.get("destino", "chat")),
            "medio": mensaje.get("medio", ""),
            "segundos": mensaje.get("segundos_pantalla", 10),
            "estilo": self._opciones.indice_de_estilo(
                mensaje.get("estilo", "clasico") if mensaje else ""),
        })
        self.sp_min.SetValue(mensaje.get("minutos_min", 10))
        self.sp_max.SetValue(mensaje.get(
            "minutos_max", mensaje.get("minutos_min", 10)))
        self.sp_entre.SetValue(mensaje.get("mensajes_entre", 0))
        self.chk_activo.SetValue(mensaje.get("activo", True))

    def _error(self):
        nombre = self.txt_nombre.GetValue()
        error = programados.validar_nombre(nombre, self._otros)
        if error:
            return error, self.txt_nombre
        texto = self.txt_texto.GetValue()
        minimo = self.sp_min.GetValue()
        maximo = self.sp_max.GetValue()
        error, _aviso = programados.validar_mensaje(
            texto, self._medio_elegido(),
            _DESTINOS[self.cho_destino.GetSelection()], minimo, maximo)
        if not error:
            return None
        return error, self._control_del_error(texto, minimo)

    def _control_del_error(self, texto, minimo):
        if not texto.strip() or len(texto) > programados.MAX_CARACTERES:
            return self.txt_texto
        if minimo < programados.MINUTOS_MINIMOS:
            return self.sp_min
        return self.sp_max

    def _confirmar(self):
        texto = self.txt_texto.GetValue()
        minimo = self.sp_min.GetValue()
        maximo = self.sp_max.GetValue()
        _error, aviso = programados.validar_mensaje(
            texto, self._medio_elegido(),
            _DESTINOS[self.cho_destino.GetSelection()], minimo, maximo)
        if aviso:
            anunciar(aviso)
        return True

    def datos(self) -> dict:
        """El mensaje tal como se guarda, sin tocar su próximo envío."""
        return {
            "nombre": self.txt_nombre.GetValue().strip(),
            "texto": self.txt_texto.GetValue(),
            "destino": _DESTINOS[self.cho_destino.GetSelection()],
            "medio": self._medio_elegido(),
            "estilo": self._opciones.clave_de_estilo(
                self.cho_estilo.GetSelection()),
            "segundos_pantalla": self.sp_segundos.GetValue(),
            "minutos_min": self.sp_min.GetValue(),
            "minutos_max": self.sp_max.GetValue(),
            "mensajes_entre": self.sp_entre.GetValue(),
            "activo": self.chk_activo.GetValue(),
        }


def abrir(padre, mensaje=None, otros=()):
    """Abre el cuadro y devuelve el mensaje, o None si se cancela."""
    return pedir(DialogoMensaje(padre, mensaje or {}, otros))
