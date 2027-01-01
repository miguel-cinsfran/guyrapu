# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pestaña Eventos: los próximos, los que están en directo y el historial.

Lee la lista con lo que la ventana le inyecta, muestra el detalle del evento
elegido, copia sus enlaces y pide sus estadísticas. Las llamadas de red van
en un hilo aparte, como las de Destinos.
"""

from __future__ import annotations

import webbrowser
from types import SimpleNamespace

import wx

from guyrapu.core import diagnostico
from guyrapu.core.idioma import N_, _
from guyrapu.restream import eventos as eventos_restream
from guyrapu.restream.api import ErrorApi
from guyrapu.ui import (
    boton_motivo, fila_del_mouse, fila_restream, formulario, menu_de_fila,
    restream_menus, tema)
from guyrapu.ui.accesibilidad import anunciar, entregar_intro, nombre_accesible
from guyrapu.ui.desplegable import crear
from guyrapu.ui.gui import copiar_al_portapapeles
from guyrapu.ui.lista_acciones import ListaConVacio
from guyrapu.ui.preferencias_comun import CampoEstado, mostrar_control
from guyrapu.ui.skin import filas
from guyrapu.voice import sound_player as _snd

abrir_navegador = webbrowser.open

# Traductores: fila sin cuenta de Restream; «Conectar cuenta» es el botón.
SIN_CUENTA = N_(
    "No hay eventos. Aquí aparecen los directos programados en tu cuenta de "
    "Restream. Usa Conectar cuenta para verlos.")
# Traductores: motivo del botón de conectar mientras Restream espera.
_MOTIVO_ESPERANDO = N_("Esperando a Restream")
# Traductores: fila de eventos vacía de verdad.
VACIO = N_(
    "No hay eventos. Aquí aparecen los directos programados en tu cuenta de "
    "Restream. Usa Actualizar para volver a leerlos.")
# Traductores: fila cuando falla la lectura; «Actualizar» es el botón de la página.
FALLO = N_(
    "No se pudieron leer los eventos de Restream. Aquí aparecen los directos "
    "programados de tu cuenta. Usa Actualizar para volver a intentarlo.")

TIPOS_POR_INDICE = (
    eventos_restream.TIPO_PROXIMOS,
    eventos_restream.TIPO_EN_DIRECTO,
    eventos_restream.TIPO_HISTORIAL,
)


class PaginaEventos(wx.Panel):

    def __init__(self, parent, leer_eventos, leer_estadisticas,
                 obtener_nombres, conectada, al_conectar=None):
        super().__init__(parent, name="PaginaEventosRestream")
        self._leer_eventos = leer_eventos
        self._leer_estadisticas = leer_estadisticas
        self._obtener_nombres = obtener_nombres
        self._esta_conectada = conectada
        self._al_conectar = al_conectar or (lambda: None)
        self._trabajo_en_curso = False
        self._conectada_antes = None
        self._eventos = []
        self._tipo = eventos_restream.TIPO_PROXIMOS
        self._primera_vez = True
        self._vivo = True
        self._crear_ui()
        self.actualizar_cuenta()

    def _crear_ui(self):
        vs = wx.BoxSizer(wx.VERTICAL)
        self._crear_mostrar(vs)
        self._crear_lista(vs)
        self._crear_detalle(vs)
        self._crear_botones(vs)
        self.SetSizer(vs)

    def _crear_mostrar(self, vs):
        self.lbl_mostrar = wx.StaticText(self, label=_("&Mostrar:"))
        self.cho_mostrar = crear(
            self, _("Mostrar"),
            [_("Próximos"), _("En directo"), _("Historial")], 0)
        self.cho_mostrar.Bind(wx.EVT_CHOICE, self._al_cambiar_mostrar)
        fila_mostrar = wx.BoxSizer(wx.HORIZONTAL)
        formulario.agregar_en_renglon(
            fila_mostrar, self.lbl_mostrar, self.cho_mostrar, expandir=False)
        vs.Add(fila_mostrar, 0, wx.TOP, 8)
        vs.AddSpacer(8)

    def _crear_lista(self, vs):
        self.lista = wx.ListBox(
            self, style=filas.estilo(), name=_("Eventos"))
        nombre_accesible(self.lista, _("Eventos"))
        filas.poner(self.lista, self._fila_dibujada, negrita=True)
        self.lista_vacia = ListaConVacio(
            self.lista, _(VACIO))
        self.lista_vacia.fijar([])
        self.lista.Bind(wx.EVT_LISTBOX, self._al_elegir)
        self.lista.Bind(wx.EVT_KEY_DOWN, self._al_tecla)
        entregar_intro(self.lista, self._al_tecla)
        self.lista.Bind(wx.EVT_CONTEXT_MENU, self._menu_contextual)
        vs.Add(self.lista, 1, wx.EXPAND)

    def _crear_detalle(self, vs):
        self.lbl_detalle = wx.StaticText(
            self, label=_("&Detalle del evento:"))
        self.detalle = CampoEstado(
            self, _("Detalle del evento"), lineas=4)
        nombre_accesible(self.detalle, self.detalle.GetName())
        vs.Add(self.lbl_detalle, 0, wx.TOP, 8)
        vs.Add(self.detalle, 0, wx.EXPAND | wx.TOP | wx.BOTTOM, 8)

    def _crear_botones(self, vs):
        self.btn_actualizar = wx.Button(
            self, label=_("A&ctualizar"), name=_("Actualizar"))
        self.btn_conectar = wx.Button(
            self, label=_("Co&nectar cuenta"), name=_("Conectar cuenta"))
        for boton in (self.btn_actualizar, self.btn_conectar):
            nombre_accesible(boton, boton.GetName())
        tema.boton_secundario(self.btn_actualizar)
        tema.boton_principal(self.btn_conectar)
        self.btn_actualizar.Bind(
            wx.EVT_BUTTON, lambda evento: self.actualizar())
        self.btn_conectar.Bind(wx.EVT_BUTTON, self._al_pulsar_conectar)
        vs.Add(formulario.fila_de_botones(
            (self.btn_actualizar, self.btn_conectar)),
            0, wx.TOP | wx.BOTTOM, 10)

    def actualizar_cuenta(self):
        conectada = self._conectada()
        for control in (self.lbl_mostrar, self.cho_mostrar,
                        self.lbl_detalle, self.detalle):
            mostrar_control(control, conectada, self.lista)
        mostrar_control(self.btn_actualizar, conectada, self.lista)
        mostrar_control(self.btn_conectar, not conectada, self.lista)
        if conectada == self._conectada_antes:
            return
        self._conectada_antes = conectada
        self.reiniciar()

    def fijar_trabajo_en_curso(self, trabajo_en_curso):
        self._trabajo_en_curso = bool(trabajo_en_curso)
        motivo = _(_MOTIVO_ESPERANDO) if trabajo_en_curso else ""
        boton_motivo.poner(
            self.btn_conectar, _("Co&nectar cuenta"), motivo)

    def _al_pulsar_conectar(self, _evento):
        if self._trabajo_en_curso:
            anunciar(f"{_(_MOTIVO_ESPERANDO)}.")
            return
        self._al_conectar()

    def al_mostrarse(self):
        """La primera vez que se muestra la pestaña, lee la lista."""
        if self._primera_vez:
            self._primera_vez = False
            self._leer()

    def reiniciar(self):
        """Olvida lo leído y deja la pestaña lista para volver a leer."""
        self._primera_vez = True
        self._eventos = []
        if self._conectada():
            self.lista_vacia.fijar([])
            self.detalle.SetValue("")
        else:
            self._sin_cuenta()

    def actualizar_nombres(self):
        """Vuelve a mostrar el detalle con los nombres de Destinos al día."""
        evento = self.seleccionado()
        if evento is not None:
            self._mostrar_detalle(evento)

    def seleccionado(self):
        indice = self.lista.GetSelection()
        if 0 <= indice < len(self._eventos):
            return self._eventos[indice]
        return None

    def _fila_dibujada(self, indice):
        if not 0 <= indice < len(self._eventos):
            return None
        return fila_restream.evento(self._eventos[indice], self._tipo)

    def copiar_enlaces(self):
        evento = self.seleccionado()
        if evento is None:
            anunciar(_("Sin selección"))
            return
        enlaces = eventos_restream.enlaces(evento)
        if not enlaces:
            _snd.reproducir("error")
            anunciar(_("Este evento no tiene enlaces todavía."))
            return
        copiar_al_portapapeles("\n".join(enlaces))
        _snd.reproducir("copiar")
        anunciar(_("Enlaces copiados."))

    def copiar_informacion(self):
        evento = self.seleccionado()
        if evento is None:
            anunciar(_("Sin selección"))
            return
        copiar_al_portapapeles(self.detalle.GetValue())
        _snd.reproducir("copiar")
        anunciar(_("Información copiada."))

    def abrir_directo(self):
        evento = self.seleccionado()
        if evento is None:
            anunciar(_("Sin selección"))
            return
        enlaces = self._enlaces_nombrados(evento)
        if not enlaces:
            anunciar(_("Este evento no tiene enlaces todavía."))
            return
        abrir_navegador(enlaces[0][1])

    def abrir_url(self, url):
        abrir_navegador(url)

    def _enlaces_nombrados(self, evento):
        nombres = self._nombres()
        enlaces = []
        for destino in evento.destinos:
            if not destino.enlace:
                continue
            nombre = (nombres.get(destino.canal_id)
                      or nombres.get(destino.id)
                      or _("Plataforma {id}").format(
                          id=destino.plataforma_id))
            enlaces.append((nombre, destino.enlace))
        return enlaces

    def estadisticas(self):
        evento = self.seleccionado()
        if evento is None:
            anunciar(_("Sin selección"))
            return
        if self._tipo == eventos_restream.TIPO_PROXIMOS:
            _snd.reproducir("error")
            anunciar(_("Un evento que no empezó no tiene estadísticas."))
            return
        if self._leer_estadisticas is None:
            return
        identificador = evento.id

        def _correr():
            try:
                leidas = self._leer_estadisticas(identificador)
            except Exception as exc:
                self._en_principal(self._fallo_estadisticas, exc)
            else:
                self._en_principal(
                    self._estadisticas_listas, identificador, leidas)

        diagnostico.crear_hilo(_correr, "RestreamEstadisticas").start()

    def actualizar(self):
        self._leer()

    def _conectada(self):
        try:
            return bool(self._esta_conectada())
        except Exception:
            return False

    def _leer(self):
        if not self._conectada():
            self._sin_cuenta()
            return
        if self._leer_eventos is None:
            return
        tipo = self._tipo

        def _correr():
            try:
                leidos = self._leer_eventos(tipo)
            except Exception as exc:
                self._en_principal(self._fallo_lectura, exc)
            else:
                self._en_principal(self._eventos_listos, leidos, tipo)

        diagnostico.crear_hilo(_correr, "RestreamEventos").start()

    def _sin_cuenta(self):
        self._eventos = []
        self.lista_vacia.fijar([], vacio=_(SIN_CUENTA))
        self.detalle.SetValue(_(
            "Conecta una cuenta de Restream en la pestaña Cuenta."))

    def _eventos_listos(self, leidos, tipo):
        if tipo != self._tipo:
            return
        self._eventos = list(leidos or ())
        self.lista_vacia.fijar(
            [eventos_restream.fila(evento, tipo)
             for evento in self._eventos],
            vacio=_(VACIO))
        self._mostrar_detalle(self.seleccionado())

    def _fallo_lectura(self, error):
        if isinstance(error, ErrorApi):
            texto = str(error).strip()
        else:
            texto = _("No se pudieron leer los eventos de Restream. "
                      "Vuelve a intentarlo.")
        self._eventos = []
        self.lista_vacia.fijar([], vacio=_(FALLO))
        self.detalle.SetValue(texto)
        _snd.reproducir("error")
        anunciar(texto)

    def _estadisticas_listas(self, identificador, leidas):
        evento = self.seleccionado()
        if evento is None or evento.id != identificador:
            return
        frase = eventos_restream.frase_estadisticas(leidas)
        texto = self.detalle.GetValue()
        if texto:
            texto += "\n"
        self.detalle.SetValue(texto + frase)
        anunciar(frase)

    def _fallo_estadisticas(self, error):
        if isinstance(error, ErrorApi):
            texto = str(error).strip()
        else:
            texto = _("No se pudieron leer las estadísticas del evento. "
                      "Vuelve a intentarlo.")
        _snd.reproducir("error")
        anunciar(texto)

    def _al_cambiar_mostrar(self, _evento):
        indice = self.cho_mostrar.GetSelection()
        if 0 <= indice < len(TIPOS_POR_INDICE):
            self._tipo = TIPOS_POR_INDICE[indice]
        self._leer()

    def _al_elegir(self, evento):
        self._mostrar_detalle(self.seleccionado())
        evento.Skip()

    def _mostrar_detalle(self, evento):
        if evento is None:
            self.detalle.SetValue("")
            return
        self.detalle.SetValue(eventos_restream.detalle(
            evento, self._nombres()))

    def _nombres(self):
        if self._obtener_nombres is None:
            return {}
        try:
            return dict(self._obtener_nombres())
        except Exception:
            return {}

    def _menu_contextual(self, evento):
        fila_del_mouse.preparar(self.lista, evento)
        evento_actual = self.seleccionado()
        if evento_actual is None:
            anunciar(_("Sin selección"))
            return
        acciones = SimpleNamespace(
            copiar=self.copiar_enlaces,
            copiar_informacion=self.copiar_informacion,
            abrir=self.abrir_directo,
            abrir_url=self.abrir_url,
            estadisticas=self.estadisticas)
        menu = restream_menus.menu_evento(
            acciones, self._enlaces_nombrados(evento_actual))
        menu_de_fila.abrir_en_lista(self.lista, menu, evento)
        menu.Destroy()

    def _al_tecla(self, evento):
        tecla = evento.GetKeyCode()
        if tecla == wx.WXK_F5:
            self.actualizar()
        elif tecla in (ord("C"), ord("c")) and evento.ControlDown():
            self.copiar_enlaces()
        elif tecla in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
            self.estadisticas()
        elif (tecla == wx.WXK_WINDOWS_MENU
              or (tecla == wx.WXK_F10 and evento.ShiftDown())):
            self._menu_contextual(evento)
        else:
            evento.Skip()

    def _en_principal(self, funcion, *args):
        def _envoltura():
            if self._vivo:
                funcion(*args)

        wx.CallAfter(_envoltura)

    def Destroy(self):
        self._vivo = False
        return super().Destroy()
