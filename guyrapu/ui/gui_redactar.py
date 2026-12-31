# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Controles accesibles para redactar mensajes de varias líneas."""

from __future__ import annotations

import wx

from guyrapu.capture import destino_chat, redaccion
from guyrapu.core import plataformas
from guyrapu.core.idioma import _
from guyrapu.ui import boton_motivo, formulario, paleta, texto_a_medida
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.desplegable import crear, llenar


def _anunciar(texto: str) -> None:
    from guyrapu.ui.accesibilidad import anunciar
    anunciar(texto)


class PanelRedactar(wx.Panel):
    def __init__(self, parent, etiqueta, maximo, al_enviar, en_dialogo=False,
                 al_preparar=None, al_enfocar=None):
        super().__init__(parent, name="PanelRedactar")
        self._iniciar_estado(maximo, al_enviar, al_preparar, al_enfocar)
        self._crear_controles(etiqueta, en_dialogo)
        self.contenido = self._armar_contenido(en_dialogo)
        if not en_dialogo:
            self.SetSizer(self.contenido)
        self.boton.Bind(wx.EVT_BUTTON, self._on_enviar)
        self.texto.Bind(wx.EVT_CHAR_HOOK, self._on_char_hook)
        if not en_dialogo:
            self.texto.Bind(wx.EVT_SET_FOCUS, self._on_foco_texto)
            self.texto.Bind(wx.EVT_TEXT, self._on_texto_cambiado)

    def _iniciar_estado(self, maximo, al_enviar, al_preparar, al_enfocar):
        self._maximo = maximo
        self._maximo_base = maximo
        self._red_limite = ""
        self._al_enviar = al_enviar
        self._al_preparar = al_preparar
        self._al_enfocar = al_enfocar
        self._motivo = ""
        self._devueltos = []
        self._destino = destino_chat.Destino()
        self._redes = ()
        self._motivos = {}
        self._maximos = {}
        self._motivo_sin_redes = ""

    def _crear_controles(self, etiqueta, en_dialogo):
        self.envio = None
        if not en_dialogo:
            # Traductores: etiqueta del cuadro combinado que elige a qué red va el mensaje.
            self.label_envio = wx.StaticText(
                self, label=_("En&viar a:"), name="EtiquetaEnviarA")
            # Traductores: nombre accesible del cuadro combinado para elegir el destino.
            self.envio = crear(self, _("Enviar a"))
            self.envio.Hide()
            self.label_envio.Hide()
            self.envio.Bind(wx.EVT_CHOICE, self._on_elegir_destino)
        self.etiqueta = wx.StaticText(
            self, label=etiqueta, name="EtiquetaRedaccion")
        self.texto = wx.TextCtrl(
            self, style=wx.TE_MULTILINE, name=_("Mensaje para el chat"))
        if en_dialogo:
            self.texto.SetMinSize((-1, 4 * self.texto.GetCharHeight() + 12))
        else:
            self.texto._al_cambiar_alto = self._al_cambiar_alto
            texto_a_medida.a_medida(self.texto, 1, 3)
        nombre_accesible(self.texto, _("Mensaje para el chat"))
        # Traductores: botón para enviar el mensaje.
        self.boton = wx.Button(
            self, label=_("E&nviar"), name=_("Enviar mensaje al chat"))

    def _armar_contenido(self, en_dialogo):
        vs = wx.BoxSizer(wx.VERTICAL)
        if en_dialogo:
            formulario.agregar_fila(vs, self.etiqueta, self.texto)
            self.btn_cancelar = wx.Button(
                self, wx.ID_CANCEL, _("&Cancelar"), name=_("Cancelar"))
            formulario.agregar_pie(vs, [self.boton, self.btn_cancelar])
            return vs
        fila_envio = wx.BoxSizer(wx.HORIZONTAL)
        fila_envio.Add(self.label_envio, 0,
                       wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
                       formulario.ETIQUETA_A_CONTROL)
        fila_envio.Add(self.envio, 1, wx.EXPAND)
        vs.Add(fila_envio, 0, wx.EXPAND | wx.BOTTOM,
               formulario.ETIQUETA_A_CONTROL)
        fila = wx.BoxSizer(wx.HORIZONTAL)
        fila.Add(self.etiqueta, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        fila.Add(self.texto, 1, wx.EXPAND | wx.RIGHT, 6)
        fila.Add(self.boton, 0, wx.ALIGN_BOTTOM)
        vs.Add(fila, 1, wx.EXPAND)
        return vs

    def establecer_motivo(self, motivo: str) -> None:
        self._motivo = motivo or ""
        base = self.boton.GetLabel().split(" (")[0]
        etiqueta = redaccion.etiqueta_con_motivo(base, self._motivo)
        if (self.boton.GetLabel() == etiqueta
                and getattr(self.boton, "_rotulo_visible", None) is not None):
            return
        boton_motivo.poner(self.boton, base, self._motivo)
        self.boton.InvalidateBestSize()
        self.Layout()

    def motivo(self) -> str:
        """Por qué no se puede enviar ahora («» si se puede)."""
        return self._motivo

    def motivo_para(self, red) -> str:
        """Por qué no se puede escribir en esa red, o «» si se puede."""
        if red in self._motivos:
            return self._motivos.get(red) or ""
        return self._motivo

    def nombre_cuadro(self) -> str:
        return self.texto.GetName()

    def actualizar_redes(self, redes, motivos, maximos,
                         motivo_sin_redes="") -> None:
        self._redes = tuple(redes)
        self._motivos = dict(motivos)
        self._maximos = dict(maximos)
        self._motivo_sin_redes = motivo_sin_redes or ""
        siguiente = self._destino.siguiente()
        if (siguiente and siguiente not in self._redes
                and siguiente not in self._motivos):
            self._destino.terminar_proximo()
        self._destino.actualizar(self._redes)
        self._refrescar_envio()

    def reiniciar_destino(self) -> None:
        self._destino.reiniciar()
        self._refrescar_envio()

    def fijar_proximo(self, red) -> None:
        self._destino.fijar_proximo(red)
        self._refrescar_envio()

    def redes_elegidas(self):
        return self._destino.elegidas(self._redes)

    def enfocar(self) -> None:
        self.texto.SetFocus()

    def devolver(self, texto: str, red="") -> bool:
        """Pone el texto si el cuadro está vacío; si no, lo guarda."""
        if self.texto.GetValue():
            self._devueltos.append((texto, red))
            return False
        self._poner_texto(texto, red)
        return True

    def _poner_texto(self, texto: str, red="") -> None:
        self.texto.SetValue(texto)
        self.texto.SetInsertionPointEnd()
        if red:
            self._destino.fijar_proximo(red)
            self._refrescar_envio()

    def mencionar(self, autor: str) -> None:
        self.texto.SetValue(redaccion.preparar_mencion(
            autor, self.texto.GetValue()))
        self.texto.SetInsertionPointEnd()

    def _poner_guardado(self) -> None:
        if not self._devueltos:
            return
        texto, red = self._devueltos.pop(0)
        self._poner_texto(texto, red)
        # Traductores: aviso al reponer un mensaje que no se envió.
        _anunciar(_("Volvió al cuadro el mensaje que no se envió."))

    def _etiqueta_opcion(self, valor) -> str:
        if valor == destino_chat.TODAS:
            # Traductores: opción del cuadro combinado para enviar a todas las redes.
            return _("Todas las redes")
        nombre = plataformas.nombre(valor) or valor
        return redaccion.etiqueta_con_motivo(
            nombre, self._motivos.get(valor, ""))

    def _mostrar_opciones(self, mostrar: bool) -> None:
        if self.envio is None or self.envio.IsShown() == mostrar:
            return
        tenia_foco = wx.Window.FindFocus() is self.envio
        for control in (self.label_envio, self.envio):
            control.Show(mostrar)
        self.InvalidateBestSize()
        self.Layout()
        if not mostrar and tenia_foco:
            self.texto.SetFocus()

    def _aplicar_limite(self, redes) -> None:
        if not redes:
            self._maximo = self._maximo_base
            self._red_limite = ""
            return
        red = min(redes, key=lambda r: self._maximos.get(
            r, self._maximo_base))
        self._maximo = self._maximos.get(red, self._maximo_base)
        self._red_limite = plataformas.nombre(red) or red

    def _refrescar_envio(self) -> None:
        if self.envio is None:
            return
        opciones = destino_chat.opciones(self._redes)
        self._mostrar_opciones(bool(opciones))
        valor = self._destino.actual(self._redes)
        if opciones:
            etiquetas = [self._etiqueta_opcion(v) for v in opciones]
            if tuple(self.envio.GetStrings()) != tuple(etiquetas):
                llenar(self.envio, etiquetas)
            indice = opciones.index(valor) if valor in opciones else 0
            if self.envio.GetSelection() != indice:
                self.envio.SetSelection(indice)
        elegidas = self._destino.elegidas(self._redes)
        usables = [r for r in elegidas if not self._motivos.get(r)]
        self._aplicar_limite(usables or elegidas)
        if opciones:
            if valor == destino_chat.TODAS:
                # Traductores: nombre accesible del cuadro de escribir cuando va a todas las redes.
                nombre = _("Mensaje para todas las redes")
            else:
                # Traductores: nombre accesible del cuadro de escribir. {red} es la red elegida.
                nombre = _("Mensaje para {red}").format(
                    red=plataformas.nombre(valor) or valor)
        else:
            nombre = _("Mensaje para el chat")
        if self.texto.GetName() != nombre:
            nombre_accesible(self.texto, nombre)
        if not elegidas:
            motivo = self._motivo_sin_redes
        elif all(self._motivos.get(r) for r in elegidas):
            motivo = self._motivos.get(elegidas[0], "")
        else:
            motivo = ""
        self.establecer_motivo(motivo)

    def _on_elegir_destino(self, _event) -> None:
        opciones = destino_chat.opciones(self._redes)
        indice = self.envio.GetSelection()
        if 0 <= indice < len(opciones):
            self._destino.elegir(opciones[indice])
        self._refrescar_envio()

    def _avisar_preparar(self) -> None:
        if self._al_preparar is not None:
            self._al_preparar()

    def _on_foco_texto(self, event) -> None:
        if self._al_enfocar is not None:
            self._al_enfocar()
        self._avisar_preparar()
        event.Skip()

    def _on_texto_cambiado(self, _event) -> None:
        if (not redaccion.limpiar(self.texto.GetValue())
                and self._destino.siguiente()):
            self._destino.terminar_proximo()
            self._refrescar_envio()
        self._avisar_preparar()

    def _al_cambiar_alto(self, alto):
        anterior = getattr(self, "_alto_caja", None)
        self._alto_caja = alto
        self.InvalidateBestSize()
        padre = self.GetParent()
        if padre is not None:
            padre.Layout()
        if anterior is None or alto <= anterior:
            return
        lista = self._lista_de_arriba()
        if lista is None:
            return
        filas = lista.GetCount()
        por_pagina = lista.GetCountPerPage()
        if not filas or por_pagina <= 0:
            return
        perdidas = max(1, round((alto - anterior) / self._alto_fila(lista)))
        if lista.GetTopItem() + por_pagina + perdidas >= filas:
            lista.EnsureVisible(filas - 1)

    def _lista_de_arriba(self):
        padre = self.GetParent()
        if padre is None:
            return None
        for hijo in padre.GetChildren():
            if isinstance(hijo, wx.ListBox):
                return hijo
        return None

    @staticmethod
    def _alto_fila(lista):
        from guyrapu.ui.skin import listas
        alto = listas._enviar(lista, 0x1A1, 0, None)
        return alto if alto > 0 else max(1, lista.GetCharHeight())

    def _on_char_hook(self, event) -> None:
        if (event.GetKeyCode() in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER)
                and not event.ShiftDown()):
            self._on_enviar(event)
            return
        event.Skip()

    def _on_enviar(self, _event) -> None:
        if self._motivo:
            _anunciar(self._motivo)
            self.enfocar()
            return
        motivo = redaccion.validar(
            self.texto.GetValue(), self._maximo, self._red_limite)
        if motivo:
            _anunciar(motivo)
            self.enfocar()
            return
        texto = redaccion.limpiar(self.texto.GetValue())
        self._al_enviar(texto)
        self._destino.terminar_proximo()
        self._refrescar_envio()
        self.texto.SetValue("")
        self._poner_guardado()
        self.enfocar()


class DialogoRedactar(wx.Dialog):
    texto_enviado = ""

    def __init__(self, parent, etiqueta, maximo, al_enviar,
                 titulo=None, motivo="", nombre_texto=None,
                 nombre_boton=None):
        # Traductores: título de la ventana para redactar.
        titulo = _("Redactar") if titulo is None else titulo
        nombre_texto = _("Texto del comentario") if nombre_texto is None else nombre_texto
        # Traductores: nombre del botón que publica.
        nombre_boton = _("Publicar") if nombre_boton is None else nombre_boton
        super().__init__(parent, title=titulo, name="DialogoRedactar")
        self.SetEscapeId(wx.ID_CANCEL)
        self._al_enviar = al_enviar
        self.panel = PanelRedactar(
            self, etiqueta, maximo, self._enviar, en_dialogo=True)
        nombre_accesible(self.panel.texto, nombre_texto)
        # Traductores: botón con el nombre que pone el llamador; {boton} es ese nombre.
        self.panel.boton.SetLabel(_("&{boton}").format(boton=nombre_boton))
        self.panel.boton.SetName(nombre_boton)
        self.panel.boton.SetDefault()
        self.panel.establecer_motivo(motivo)
        formulario.ajustar_tamano(self, self.panel, self.panel.contenido)
        self.panel.btn_cancelar.Bind(
            wx.EVT_BUTTON, lambda e: self.EndModal(wx.ID_CANCEL))
        paleta.pintar_ventana(self)

    def _enviar(self, texto) -> None:
        self.texto_enviado = texto
        if self._al_enviar:
            self._al_enviar(texto)
        self.EndModal(wx.ID_OK)
