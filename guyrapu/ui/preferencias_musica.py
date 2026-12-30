# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Página Música del diálogo de Preferencias.

Dueña de sus controles y de su guardado propio. El diálogo la construye
por composición y copia solo los controles que lee su tabla de opciones
simples.
"""

from __future__ import annotations

import wx

from guyrapu.core import catalogo_ajustes
from guyrapu.core import diagnostico, musica_decir
from guyrapu.core import config as cfg
from guyrapu.core import config_musica
from guyrapu.core.idioma import _
from guyrapu.music import atenuacion
from guyrapu.ui import formulario, opciones_musica
from guyrapu.ui.accesibilidad import ContadorAccesible, anunciar, nombre_accesible
from guyrapu.ui.deslizador import deslizador_accesible
from guyrapu.ui.tema import _T, _tc
from guyrapu.ui.preferencias_comun import (EleccionTexto, crear_panel,
                                           fila_label, nombrar_selector_carpeta)


# Filas de música de `_OPCIONES_SIMPLES` en `gui_preferencias`: misma tabla, mismo orden.
OPCIONES_MUSICA = (
    ("chk_musica_aleatorio", "musica", "aleatorio"),
    ("chk_musica_repetir", "musica", "repetir"),
    ("chk_musica_retomar", "musica", "retomar"),
    ("sp_musica_cruce", "musica", "cruce"),
    ("cho_musica_decir", "musica", "decir"),
    ("chk_musica_decir_pausa", "musica", "decir_pausa"),
    ("sp_musica_volumen", "musica", "volumen"),
    ("chk_musica_normalizar", "musica", "normalizar"),
    ("chk_musica_preguntar_igualar", "musica", "preguntar_igualar"),
) + tuple(
    (f"chk_musica_atenuar_{fuente.id}", "musica", f"atenuar_{fuente.id}")
    for fuente in atenuacion.FUENTES
) + (
    ("sp_musica_volumen_atenuado", "musica", "volumen_atenuado"),
    ("chk_musica_atajos_globales", "musica", "atajos_globales"),
    ("chk_musica_teclas_multimedia", "musica", "teclas_multimedia"),
)


class PaginaMusica:
    """Página Música: carpeta, orden, repetición, aviso, volumen, igualación y salida."""

    def __init__(self, ventana, config):
        self._ventana = ventana
        self._config = config

    def construir(self, parent):
        p = crear_panel(parent, "PagMusica")
        vs = wx.BoxSizer(wx.VERTICAL)
        reproduccion = formulario.agregar_seccion(vs, p, _("Reproducción"))
        self._musica_carpeta(p, reproduccion)
        self._musica_orden(p, reproduccion)
        anuncios = formulario.agregar_seccion(vs, p, _("Anuncios"))
        self._musica_anuncios(p, anuncios)
        volumen = formulario.agregar_seccion(vs, p, _("Volumen"))
        self._musica_volumen(p, volumen)
        salida = formulario.agregar_seccion(vs, p, _("Salida y atajos"))
        self._musica_salida(p, salida)
        self._musica_atajos(p, salida)
        self._musica_pedidos(p, vs)
        formulario.armar_pagina(p, vs)
        return p

    def _musica_pedidos(self, p, vs):
        interior = formulario.agregar_seccion(
            vs, p, _("Pedidos del público"))
        self._pedidos_donde(p, interior)
        self._pedidos_contadores(p, interior)
        self._pedidos_casillas(p, interior)

    def _pedidos_donde(self, padre, interior):
        rotulo = fila_label(padre, _("Reproducir pedidos:"))
        self.cho_musica_pedidos_donde = EleccionTexto(
            padre,
            ((config_musica.DONDE_FINAL, _("Al final de la cola")),
             (config_musica.DONDE_CONTINUACION,
              _("Antes que el resto de la cola")),
             (config_musica.DONDE_AHORA, _("Al momento, cortando el tema actual"))),
            normalizar=config_musica.normalizar_donde,
            name=_("Reproducir pedidos"))
        _tc(self.cho_musica_pedidos_donde)
        self.cho_musica_pedidos_donde.SetValue(config_musica.normalizar_donde(
            self._config.get("musica_pedidos_donde")))
        formulario.agregar_fila(interior, rotulo, self.cho_musica_pedidos_donde)

    def _pedidos_contadores(self, padre, interior):
        for atributo, etiqueta, nombre, minimo, maximo, defecto, clave in (
                ("sp_musica_pedidos_duracion",
                 _("Duración má&xima de un pedido (minutos):"),
                 _("Duración máxima de un pedido, en minutos"), 1, 60, 10,
                 "musica_pedidos_duracion"),
                ("sp_musica_pedidos_persona",
                 _("Pedidos pendientes por persona:"),
                 _("Pedidos pendientes por persona"), 1, 10, 2,
                 "musica_pedidos_persona"),
                ("sp_musica_pedidos_total",
                 _("Pedidos pendientes en total:"),
                 _("Pedidos pendientes en total"), 1, 50, 10,
                 "musica_pedidos_total")):
            rotulo = fila_label(padre, etiqueta)
            control = ContadorAccesible(
                padre, min=minimo, max=maximo, name=nombre)
            control.SetValue(int(self._config.get(clave, defecto)))
            setattr(self, atributo, control)
            formulario.agregar_fila(interior, rotulo, control, numerico=True)

    def _pedidos_casillas(self, padre, interior):
        # Sin letra libre en la página: el texto se traduce al construir y se
        # usa igual para el rótulo y el nombre accesible.
        responder = _("Responder en el chat cuando un pedido no se agrega")
        self.chk_musica_pedidos_responder = wx.CheckBox(
            padre, label=responder, name=responder)
        self.chk_musica_pedidos_bloquear = wx.CheckBox(
            padre, label=_("Rechazar temas con palabras blo&queadas"),
            name=_("Rechazar temas con palabras bloqueadas"))
        for casilla, clave in (
                (self.chk_musica_pedidos_responder,
                 "musica_pedidos_responder"),
                (self.chk_musica_pedidos_bloquear, "musica_pedidos_bloquear")):
            casilla.SetForegroundColour(_T.text)
            casilla.SetValue(bool(self._config.get(clave, True)))
        formulario.agregar_casillas(
            interior, (self.chk_musica_pedidos_responder,))
        formulario.agregar_casillas(
            interior, (self.chk_musica_pedidos_bloquear,))

    def _musica_carpeta(self, p, vs):
        rotulo = fila_label(p, _("Carpeta de &música:"))
        carpeta = str(self._config.get("musica_carpeta", "") or "")
        self.dir_musica_carpeta = wx.DirPickerCtrl(
            p, path=carpeta, name=_("Carpeta de música"),
            message=_("Elige la carpeta de música"))
        nombrar_selector_carpeta(self.dir_musica_carpeta)
        # La función nombra el campo para las descargas; acá el campo es la
        # carpeta de música.
        if hasattr(self.dir_musica_carpeta, "GetTextCtrl"):
            nombre_accesible(self.dir_musica_carpeta.GetTextCtrl(),
                             _("Carpeta de música"))
        formulario.agregar_fila(vs, rotulo, self.dir_musica_carpeta)

    def _musica_orden(self, p, vs):
        self.chk_musica_aleatorio = wx.CheckBox(
            p, label=_("Orden &aleatorio"),
            name="MusicaAleatorio")
        self.chk_musica_aleatorio.SetForegroundColour(_T.text)
        formulario.agregar_casillas(vs, (self.chk_musica_aleatorio,))

        rotulo = fila_label(p, _("&Repetir:"))
        # Traductores: opción de no repetir la música.
        self.chk_musica_repetir = EleccionTexto(
            p, (("no", _("No")), ("todo", _("Toda la cola")),
                 ("tema", _("Esta canción"))),
            normalizar=cfg.normalizar_repetir, name=_("Repetir la música"))
        _tc(self.chk_musica_repetir)
        formulario.agregar_fila(vs, rotulo, self.chk_musica_repetir)

        self.chk_musica_retomar = wx.CheckBox(
            p, label=_("Recordar ú&ltima lista al abrir"),
            name="MusicaRetomar")
        self.chk_musica_retomar.SetForegroundColour(_T.text)
        formulario.agregar_casillas(vs, (self.chk_musica_retomar,))

        rotulo = fila_label(p, _("&Fundido entre canciones, en segundos:"))
        minimo, maximo = catalogo_ajustes.rango("musica", "cruce")
        self.sp_musica_cruce = ContadorAccesible(
            p, min=minimo, max=maximo,
            name=_("Fundido entre canciones, en segundos"))
        formulario.agregar_fila(vs, rotulo, self.sp_musica_cruce, numerico=True)

    def _musica_anuncios(self, p, vs):
        rotulo = fila_label(p, _("Anunciar al cambiar &de canción:"))
        # Traductores: no decir nada al cambiar de canción.
        self.cho_musica_decir = EleccionTexto(
            p, (("nada", _("Nada")), ("titulo", _("El título")),
                ("titulo_artista", _("El título y el artista")), ("artista", _("Solo el artista"))),
            normalizar=musica_decir.normalizar, name=_("Anunciar al cambiar de canción"))
        _tc(self.cho_musica_decir)
        formulario.agregar_fila(vs, rotulo, self.cho_musica_decir)
        self.chk_musica_decir_pausa = wx.CheckBox(
            p, label=_("A&nunciar pausa, reanudación y vuelta al comienzo"),
            name="MusicaDecirPausa")
        self.chk_musica_decir_pausa.SetForegroundColour(_T.text)
        formulario.agregar_casillas(vs, (self.chk_musica_decir_pausa,))

    def _musica_volumen(self, p, vs):
        rotulo = fila_label(p, _("&Volumen de la música:"))
        minimo, maximo = catalogo_ajustes.rango("musica", "volumen")
        self.sp_musica_volumen = deslizador_accesible(
            p, minimo=minimo, maximo=maximo, inicial=0, paso=1,
            nombre=_("Volumen de la música"))
        formulario.agregar_fila(vs, rotulo, self.sp_musica_volumen,
                                expandir=False)

        self._casilla_igualar(p, vs)
        self._atenuacion(p, vs)

    def _musica_salida(self, p, vs):
        # Al abrir no se consulta VLC: la lista se arma solo con la salida
        # guardada (o la predeterminada) y se completa con el botón.
        rotulo = fila_label(p, _("Salida de a&udio de la música:"))
        etiquetas, identificadores, seleccion = opciones_musica.opciones_salida(
            str(self._config.get("musica_salida", "") or ""),
            str(self._config.get("musica_salida_nombre", "") or ""), [])
        self._musica_salidas_ids = identificadores
        self.cho_musica_salida = wx.Choice(
            p, choices=etiquetas, name=_("Salida de audio de la música"))
        self.cho_musica_salida.SetSelection(seleccion)
        formulario.agregar_fila(vs, rotulo, self.cho_musica_salida)

        self.btn_buscar_salidas = wx.Button(
            p, label=_("&Buscar salidas de audio"),
            name=_("Buscar salidas de audio"))
        formulario.agregar_fila(vs, None, self.btn_buscar_salidas,
                                expandir=False)
        self.btn_buscar_salidas.Bind(wx.EVT_BUTTON, self._buscar_salidas)

    def _casilla_igualar(self, p, vs):
        self.chk_musica_normalizar = wx.CheckBox(
            p, label=_("&Igualar volumen de las canciones"),
            name=_("Igualar volumen de las canciones"))
        self.chk_musica_normalizar.SetForegroundColour(_T.text)

        self.chk_musica_preguntar_igualar = wx.CheckBox(
            p, label=_("Pr&eguntar al abrir Música si igualar el volumen"),
            name=_("Preguntar al abrir Música si igualar el volumen"))
        self.chk_musica_preguntar_igualar.SetForegroundColour(_T.text)
        formulario.agregar_casillas(vs, (
            self.chk_musica_normalizar, self.chk_musica_preguntar_igualar))

    def _atenuacion(self, p, vs):
        rotulo = fila_label(p, _("V&olumen de la música al bajarla:"))
        minimo, maximo = catalogo_ajustes.rango("musica", "volumen_atenuado")
        self.sp_musica_volumen_atenuado = deslizador_accesible(
            p, minimo=minimo, maximo=maximo,
            inicial=atenuacion.VOLUMEN_FABRICA, paso=1,
            nombre=_("Volumen de la música al bajarla"))
        formulario.agregar_fila(
            vs, rotulo, self.sp_musica_volumen_atenuado, expandir=False)

        casillas = []
        for fuente in atenuacion.FUENTES:
            nombre = _(fuente.rotulo)
            casilla = wx.CheckBox(
                p, label=nombre, name=nombre.replace("&", ""))
            casilla.SetForegroundColour(_T.text)
            setattr(self, f"chk_musica_atenuar_{fuente.id}", casilla)
            casillas.append(casilla)
        formulario.agregar_casillas(vs, casillas)

    def _musica_atajos(self, p, vs):
        self.chk_musica_atajos_globales = wx.CheckBox(
            p, label=_("Usar atajos de música en cualquier a&plicación"),
            name="MusicaAtajosGlobales")
        self.chk_musica_atajos_globales.SetForegroundColour(_T.text)

        self.chk_musica_teclas_multimedia = wx.CheckBox(
            p, label=_("Usar &teclas multimedia del teclado"),
            name=_("Usar teclas multimedia del teclado"))
        self.chk_musica_teclas_multimedia.SetForegroundColour(_T.text)
        formulario.agregar_casillas(vs, (
            self.chk_musica_atajos_globales,
            self.chk_musica_teclas_multimedia))

    def _buscar_salidas(self, event):
        # Consultar libVLC puede tardar, por eso nunca corre en la interfaz.
        def consultar():
            try:
                from guyrapu.music import consultas_vlc
                salidas = consultas_vlc.salidas_audio()
            except Exception:
                salidas = []
            wx.CallAfter(self._salidas_encontradas, salidas)

        diagnostico.crear_hilo(consultar, "SalidasAudioPrefs").start()

    def _salidas_encontradas(self, salidas):
        if not self._ventana:   # el diálogo pudo cerrarse mientras libVLC respondía
            return
        elegida = self.cho_musica_salida.GetSelection()
        if 0 <= elegida < len(self._musica_salidas_ids):
            elegida_id = self._musica_salidas_ids[elegida]
        else:
            elegida_id = ""
        elegida_nombre = ("" if not elegida_id
                          else self.cho_musica_salida.GetStringSelection())
        etiquetas, identificadores, seleccion = opciones_musica.opciones_salida(
            elegida_id, elegida_nombre, salidas or [])
        self._musica_salidas_ids = identificadores
        self.cho_musica_salida.Set(etiquetas)
        self.cho_musica_salida.SetSelection(seleccion)
        cantidad = len({ident for ident, _nombre in (salidas or []) if ident})
        if cantidad == 1:
            anunciar(_("Se encontró 1 salida de audio"))
        elif cantidad:
            anunciar(_("Se encontraron {cantidad} salidas de audio").format(
                cantidad=cantidad))
        else:
            anunciar(_("No se encontraron salidas de audio"))

    def guardar(self, fijar, en_memoria):
        # La carpeta se guarda codificada igual que la lee el cargador; la
        # salida guarda su id y su nombre para no perderla.
        carpeta_musica = self.dir_musica_carpeta.GetPath()
        fijar("musica", "carpeta", cfg.codificar_texto_ini(carpeta_musica))
        en_memoria["musica_carpeta"] = carpeta_musica
        elegida_musica = self.cho_musica_salida.GetSelection()
        if 0 <= elegida_musica < len(self._musica_salidas_ids):
            salida_musica = self._musica_salidas_ids[elegida_musica]
        else:
            salida_musica = ""
        nombre_salida = ("" if not salida_musica
                         else self.cho_musica_salida.GetStringSelection())
        fijar("musica", "salida", salida_musica)
        en_memoria["musica_salida"] = salida_musica
        fijar("musica", "salida_nombre", cfg.codificar_texto_ini(nombre_salida))
        en_memoria["musica_salida_nombre"] = nombre_salida
        self._guardar_pedidos(fijar, en_memoria)

    def _guardar_pedidos(self, fijar, en_memoria):
        donde = self.cho_musica_pedidos_donde.GetValue()
        fijar("musica", "pedidos_donde", donde)
        en_memoria["musica_pedidos_donde"] = donde
        minutos = int(self.sp_musica_pedidos_duracion.GetValue())
        fijar("musica", "pedidos_duracion", str(minutos))
        en_memoria["musica_pedidos_duracion"] = minutos
        por_persona = int(self.sp_musica_pedidos_persona.GetValue())
        fijar("musica", "pedidos_persona", str(por_persona))
        en_memoria["musica_pedidos_persona"] = por_persona
        total = int(self.sp_musica_pedidos_total.GetValue())
        fijar("musica", "pedidos_total", str(total))
        en_memoria["musica_pedidos_total"] = total
        responder = self.chk_musica_pedidos_responder.GetValue()
        fijar("musica", "pedidos_responder", "true" if responder else "false")
        en_memoria["musica_pedidos_responder"] = responder
        bloquear = self.chk_musica_pedidos_bloquear.GetValue()
        fijar("musica", "pedidos_bloquear", "true" if bloquear else "false")
        en_memoria["musica_pedidos_bloquear"] = bloquear
