# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Mensajes automáticos: la lista y todas sus acciones.

Cada cambio se guarda al momento. El panel vive en la ventana Interacción y,
al cerrarla, la ventana principal relee la lista del disco.
"""

from __future__ import annotations

import wx

from guyrapu.capture import programados
from guyrapu.core import paths
from guyrapu.core.idioma import N_, _, ngettext
from guyrapu.interaction import coleccion, descripcion_disparador
from guyrapu.obs import estilo_segun_chat, estilos_aviso
from guyrapu.ui import fila_interaccion
from guyrapu.ui import mensaje_automatico_cuadro, probar_aviso
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.ui.lista_acciones import Accion
from guyrapu.ui.pagina_de_lista import (
    BORDE_LISTA, BORDE_ROTULO, ESPACIO_LISTA_BOTONES)
from guyrapu.ui.panel_de_coleccion import PanelDeColeccion
from guyrapu.ui.preferencias_comun import ANCHO_NOTA
from guyrapu.ui.tema import _T

EXPLICACION = N_(
    "Los mensajes automáticos se muestran a intervalos en el chat del directo, "
    "en el vídeo o en los dos. Para el chat se necesita la sesión de Google "
    "iniciada y un directo de YouTube conectado. El intervalo mínimo es de 5 "
    "minutos y cada mensaje admite 200 caracteres. YouTube suele bloquear los "
    "enlaces en el chat: escribe el nombre de usuario en lugar del enlace "
    "completo.")
VACIO = N_(
    "No hay mensajes automáticos. Aquí aparecen los mensajes que se envían "
    "solos cada cierto tiempo, como tus redes. Pueden ir al chat, al vídeo "
    "o a los dos. Usa Agregar para crear uno.")


class PanelMensajesAutomaticos(PanelDeColeccion):
    """La lista de mensajes automáticos con sus acciones, fuera de cualquier ventana."""

    NOMBRE_PANEL = "PanelMensajesAutomaticos"
    ROTULO = N_("Lista de &mensajes:")
    NOMBRE_LISTA = "ListaProgramados"
    NOMBRE_ACCESIBLE = N_("Mensajes automáticos guardados")
    VACIO = VACIO
    BOTONES = ("agregar", "editar", "pausar")
    BORDE_SUPERIOR_LISTA = False
    ALMACEN = programados
    TIPO_PAQUETE = "avisos"
    TEXTO_AGREGADO = N_("Mensaje agregado")
    TEXTO_GUARDADO = N_("Mensaje guardado")
    TEXTO_RENOMBRADO = N_("Nombre cambiado")
    TEXTO_DUPLICADO = N_("Mensaje duplicado")
    TEXTO_ELIMINADO = N_("Mensaje eliminado")
    TEXTO_ACTIVO = N_("Activo")
    TEXTO_PAUSADO = N_("Pausado")
    TEXTO_SIN_EXPORTAR = N_("No hay mensajes automáticos para exportar.")
    TITULO_EXPORTAR = N_("Exportar mensajes automáticos")
    TITULO_IMPORTAR = N_("Importar mensajes automáticos")
    PREGUNTA_ELIMINAR = N_("¿Quieres eliminar el mensaje «{nombre}»?")
    TITULO_ELIMINAR = N_("Eliminar mensaje automático")
    TITULO_NOMBRE = N_("Cambiar nombre")
    ROTULO_NOMBRE = N_("&Nombre:")
    ACCION_NOMBRE = N_("Cambiar &nombre")
    PREGUNTA_REEMPLAZO = N_(
        "Ya hay mensajes llamados {nombres}. ¿Quieres reemplazarlos?")

    def __init__(self, padre, principal):
        super().__init__(padre)
        self._padre = principal
        self._ruta = paths.mensajes_programados()
        self._elementos = programados.cargar(self._ruta)
        self.crear_controles()

    def _antes_de_lista(self, vs):
        nota = wx.StaticText(
            self, name="ExplicacionMensajes", label=_(EXPLICACION))
        nota.SetForegroundColour(_T.dim)
        nota.Wrap(ANCHO_NOTA)
        vs.Add(nota, 0, wx.LEFT | wx.RIGHT | wx.TOP, BORDE_ROTULO)
        vs.AddSpacer(ESPACIO_LISTA_BOTONES)
        self.chk_programados = wx.CheckBox(
            self, label=_("Acti&var mensajes automáticos"),
            name="ActivarProgramados")
        self.chk_programados.SetValue(
            bool(self._padre._config.get("programados_activo", False)))
        self.chk_programados.Bind(wx.EVT_CHECKBOX, self._al_alternar)
        vs.Add(self.chk_programados, 0, wx.LEFT | wx.RIGHT, BORDE_LISTA)
        vs.AddSpacer(ESPACIO_LISTA_BOTONES)

    def _armar_acciones(self):
        return (
            Accion("agregar", _("A&gregar"), self.agregar,
                   necesita_elemento=False),
            Accion("editar", _("&Editar"), self.editar, tecla="intro"),
            Accion("renombrar", _("Cambiar n&ombre"), self.renombrar,
                   tecla="f2"),
            Accion("duplicar", _("&Duplicar"), self.duplicar, tecla="ctrl+d"),
            Accion("subir", _("&Subir"), lambda: self._mover(-1),
                   tecla="alt+flecha_arriba"),
            Accion("bajar", _("Ba&jar"), lambda: self._mover(1),
                   tecla="alt+flecha_abajo"),
            Accion("pausar", _("&Pausar o reanudar"), self.pausar),
            Accion("escuchar", _("Escuc&har"), self._escuchar),
            Accion("probar", _("Pro&bar"), self._probar),
            Accion("eliminar", _("E&liminar"), self.eliminar,
                   tecla="suprimir"),
            Accion("exportar", _("Expo&rtar"), self.exportar,
                   necesita_elemento=False),
            Accion("importar", _("&Importar"), self.importar,
                   necesita_elemento=False),
        )

    def _textos(self):
        return [programados.describir_mensaje(mensaje)
                for mensaje in self._elementos]

    def _fila_dibujada(self, indice):
        if not 0 <= indice < len(self._elementos):
            return None
        return fila_interaccion.mensaje(self._elementos[indice])

    def _abrir_cuadro(self, actual, otros):
        return mensaje_automatico_cuadro.abrir(self, actual, otros)

    def _elemento_nuevo(self, datos):
        datos["proximo"] = 0.0
        return datos

    def _elemento_editado(self, actual, datos):
        datos["proximo"] = actual.get("proximo", 0.0)
        return datos

    def _preparar_copia(self, elemento):
        copia = super()._preparar_copia(elemento)
        copia["proximo"] = 0.0
        return copia

    def _validar_nombre(self, _actual, texto, otros):
        return programados.validar_nombre(
            texto.strip(), [otro["nombre"] for otro in otros])

    def _elemento_importado(self, elemento, _extra):
        mensaje = programados._normalizar_mensaje(elemento)
        mensaje["activo"] = False
        mensaje["proximo"] = 0.0
        return mensaje

    def _texto_importado(self, cantidad):
        return ngettext("Se importó un mensaje.",
                        "Se importaron {n} mensajes.",
                        cantidad).format(n=cantidad)

    def _al_alternar(self, _evento):
        from guyrapu.ui import comando_mensajes_automaticos
        comando_mensajes_automaticos.alternar(self._padre)
        self.chk_programados.SetValue(
            bool(self._padre._config.get("programados_activo", False)))

    def _mover(self, paso):
        indice = self.elegido()
        if indice is None:
            return
        nuevo = coleccion.mover(self._elementos, indice, paso)
        if nuevo is None:
            self._anunciar_posicion(indice)
            return
        self.guardar()
        self.fijar(nuevo)
        self._anunciar_posicion(nuevo)

    def _anunciar_posicion(self, indice):
        anunciar(_("Posición {n} de {total}").format(
            n=indice + 1, total=len(self._elementos)))

    def _escuchar(self):
        indice = self.elegido()
        if indice is None:
            return
        mensaje = self._elementos[indice]
        texto = mensaje.get("texto", "")
        medio = descripcion_disparador.medio(mensaje.get("medio", ""))
        if mensaje.get("destino") not in ("video", "ambos"):
            anunciar(" ".join(parte for parte in (texto, medio) if parte))
            return
        usuario = estilos_aviso.cargar_estilos(paths.estilos_avisos())
        por_tipo = estilo_segun_chat.predeterminados()
        estilo = estilos_aviso.buscar_para(
            mensaje.get("estilo", ""), "mensaje", usuario, por_tipo)
        anunciar(_("{texto}. Estilo: {estilo}.").format(
            texto=f"{texto}. {medio}" if medio else texto,
            estilo=_(estilo.get("nombre", ""))))

    def _probar(self):
        indice = self.elegido()
        if indice is None:
            return
        mensaje = self._elementos[indice]
        texto = mensaje.get("texto", "")
        if mensaje.get("destino") not in ("video", "ambos"):
            probar_aviso.probar(None, None, al_chat=texto)
            return
        usuario = estilos_aviso.cargar_estilos(paths.estilos_avisos())
        por_tipo = estilo_segun_chat.predeterminados()
        estilo = estilos_aviso.buscar_para(
            mensaje.get("estilo", ""), "mensaje", usuario, por_tipo)
        if mensaje.get("destino") == "ambos":
            probar_aviso.probar(texto, estilo, al_chat=texto)
        else:
            probar_aviso.probar(texto, estilo)
