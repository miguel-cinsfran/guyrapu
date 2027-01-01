# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuadro que edita un estilo del vídeo.

Recoge los datos y valida: no guarda. La colección y el disco los maneja la
ventana de estilos del vídeo.
"""

from __future__ import annotations

import uuid

import wx

from guyrapu.core.idioma import N_, _
from guyrapu.obs import estilos_aviso
from guyrapu.ui import confirmar, estilo_opciones, formulario
from guyrapu.ui.accesibilidad import DecimalAccesible
from guyrapu.ui.cuadro_edicion import (CuadroEdicion, campo, casilla,
                                       contador, pedir)
from guyrapu.ui.preferencias_comun import (EleccionTexto, fila_label,
                                           nombre_de_etiqueta)

TITULO_AGREGAR = N_("Agregar estilo del vídeo")
TITULO_EDITAR = N_("Editar estilo del vídeo")
ZONA_AUTOMATICA = N_("Según la orientación")


def clave_nueva(usados) -> str:
    """Una clave que no usa ningún estilo de fábrica ni del usuario."""
    claves = {estilo["clave"] for estilo in estilos_aviso.FABRICA}
    claves.update(estilo.get("clave") for estilo in usados)
    while True:
        clave = "estilo_" + uuid.uuid4().hex[:12]
        if clave not in claves:
            return clave


class DialogoEstilo(CuadroEdicion):
    """Todos los campos de un estilo del vídeo."""

    ajusta_con_fit = True

    def __init__(self, padre, estilo, otros):
        self._otros = list(otros)
        self._base = (dict(estilo) if estilo
                      else dict(estilos_aviso.FABRICA[0], nombre="", clave=""))
        self._clave = (self._base.get("clave", "") if estilo
                       else clave_nueva(self._otros))
        super().__init__(
            padre,
            _(TITULO_EDITAR if estilo else TITULO_AGREGAR),
            "DialogoEstiloVideo", nombre_panel="PanelEstiloVideo")

    def _crear_controles(self):
        panel = self.panel
        izquierda = wx.BoxSizer(wx.VERTICAL)
        derecha = wx.BoxSizer(wx.VERTICAL)
        self._crear_nombre(panel, izquierda)
        self._crear_texto(panel, izquierda)
        self._crear_contorno_fondo(panel, derecha)
        self._crear_posicion(panel, derecha)
        formulario.columnas(self.vertical, izquierda, derecha)
        self._crear_animacion(panel, self.vertical)

    def _crear_nombre(self, panel, columna):
        vs = formulario.agregar_seccion(columna, panel, _("Estilo"))
        rotulo = fila_label(panel, _("&Nombre:"))
        self.txt_nombre = campo(panel, _("&Nombre:"))
        formulario.agregar_fila(vs, rotulo, self.txt_nombre)

    def _crear_texto(self, panel, columna):
        vs = formulario.agregar_seccion(columna, panel, _("Texto"))
        rotulo = fila_label(panel, _("&Fuente:"))
        self._fuente = estilo_opciones.Fuente(
            panel, _("&Fuente:"), self._base.get("fuente", ""))
        self.cho_fuente = self._fuente.control
        formulario.agregar_fila(vs, rotulo, self.cho_fuente)
        rotulo = fila_label(panel, _("&Tamaño (% del vídeo):"))
        self.sp_tamano = DecimalAccesible(
            panel, min=2, max=15, initial=5, inc=0.5,
            name=nombre_de_etiqueta(_("&Tamaño (% del vídeo):")))
        self.sp_tamano.SetDigits(1)
        etiqueta, self._color_texto = self._campo_color(
            panel, _("Color del te&xto:"),
            self._base.get("color_texto", ""))
        self.cho_color_texto = self._color_texto.control
        formulario.agregar_par(
            vs, (rotulo, self.sp_tamano, True),
            (etiqueta, self.cho_color_texto, False))
        self.chk_negrita = casilla(panel, _("Ne&grita"))
        formulario.agregar_fila(vs, None, self.chk_negrita)

    def _crear_posicion(self, panel, columna):
        vs = formulario.agregar_seccion(columna, panel, _("Posición"))
        etiqueta_alineacion, self.cho_alineacion = self._eleccion(
            panel, _("A&lineación:"), estilo_opciones.opciones_alineacion())
        etiqueta_zona, self.cho_zona = self._eleccion(
            panel, _("&Zona:"), self._opciones_zona())
        formulario.agregar_par(
            vs, (etiqueta_alineacion, self.cho_alineacion, False),
            (etiqueta_zona, self.cho_zona, False))

    def _crear_contorno_fondo(self, panel, columna):
        vs = formulario.agregar_seccion(
            columna, panel, _("Contorno y fondo"))
        self._color_contorno, self.sp_ancho = self._fila_color_y_contador(
            vs, panel, _("Color del c&ontorno:"),
            self._base.get("color_contorno", ""),
            _("Anc&ho del contorno:"), 12)
        self.cho_color_contorno = self._color_contorno.control
        self._color_fondo, self.sp_opacidad = self._fila_color_y_contador(
            vs, panel, _("Color del fon&do:"),
            self._base.get("color_fondo", ""),
            _("O&pacidad del fondo:"), 100)
        self.cho_color_fondo = self._color_fondo.control
        self.chk_esquinas = casilla(panel, _("Es&quinas redondeadas"))
        self.chk_sombra = casilla(panel, _("So&mbra"))
        formulario.agregar_casillas(
            vs, (self.chk_esquinas, self.chk_sombra),
            entre_columnas=formulario.ENTRE_COLUMNAS)

    def _crear_animacion(self, panel, columna):
        vs = formulario.agregar_seccion(columna, panel, _("Animación"))
        etiqueta_entrada, self.cho_entrada = self._eleccion(
            panel, _("Animación de &entrada:"),
            estilo_opciones.opciones_entrada())
        etiqueta_ms_entrada, self.sp_ms_entrada = self._numero(
            panel, _("Ent&rada (milisegundos):"), 100, 1000, 350)
        etiqueta_salida, self.cho_salida = self._eleccion(
            panel, _("Animación de &salida:"),
            estilo_opciones.opciones_salida())
        etiqueta_ms_salida, self.sp_ms_salida = self._numero(
            panel, _("Sal&ida (milisegundos):"), 100, 1000, 250)
        formulario.agregar_cuarteto(
            vs, (etiqueta_entrada, self.cho_entrada, False),
            (etiqueta_ms_entrada, self.sp_ms_entrada, True),
            (etiqueta_salida, self.cho_salida, False),
            (etiqueta_ms_salida, self.sp_ms_salida, True))

    def _opciones_zona(self):
        return [(clave, _(ZONA_AUTOMATICA) if clave == "automatica" else nombre)
                for clave, nombre in estilo_opciones.opciones_zona()]

    def _fila_color_y_contador(self, columna, panel, rotulo_color, codigo,
                               rotulo_contador, maximo):
        etiqueta_color, color = self._campo_color(panel, rotulo_color, codigo)
        etiqueta_contador = fila_label(panel, rotulo_contador)
        control = contador(panel, rotulo_contador, 0, maximo, 0)
        formulario.agregar_par(
            columna, (etiqueta_color, color.control, False),
            (etiqueta_contador, control, True))
        return color, control

    def _eleccion(self, panel, rotulo, opciones):
        etiqueta = fila_label(panel, rotulo)
        control = EleccionTexto(panel, opciones,
                                name=nombre_de_etiqueta(rotulo))
        return etiqueta, control

    def _numero(self, panel, rotulo, minimo, maximo, inicial):
        etiqueta = fila_label(panel, rotulo)
        control = DecimalAccesible(
            panel, min=minimo, max=maximo, initial=inicial, inc=50,
            name=nombre_de_etiqueta(rotulo))
        control.SetDigits(0)
        return etiqueta, control

    def _campo_color(self, panel, rotulo, codigo):
        etiqueta = fila_label(panel, rotulo)
        color = estilo_opciones.Color(panel, rotulo, codigo)
        return etiqueta, color

    def _cargar(self):
        self.txt_nombre.SetValue(self._base.get("nombre", ""))
        self.sp_tamano.SetValue(float(self._base.get("tamano", 5)))
        self.chk_negrita.SetValue(bool(self._base.get("negrita", False)))
        self.sp_ancho.SetValue(int(self._base.get("ancho_contorno", 0)))
        self.sp_opacidad.SetValue(int(self._base.get("opacidad_fondo", 0)))
        self.cho_alineacion.SetValue(self._base.get("alineacion", "izquierda"))
        self.cho_zona.SetValue(self._base.get("zona", "automatica"))
        self.cho_entrada.SetValue(self._base.get("entrada", "suave"))
        self.sp_ms_entrada.SetValue(float(self._base.get("ms_entrada", 350)))
        self.cho_salida.SetValue(self._base.get("salida", "fundido"))
        self.sp_ms_salida.SetValue(float(self._base.get("ms_salida", 250)))
        self.chk_esquinas.SetValue(
            self._base.get("esquinas", "redondeadas") == "redondeadas")
        self.chk_sombra.SetValue(bool(self._base.get("sombra", False)))

    def datos(self) -> dict:
        """El estilo tal como se guarda, con su clave estable."""
        return {
            "clave": self._clave,
            "nombre": self.txt_nombre.GetValue().strip(),
            "fuente": self._fuente.valor(),
            "tamano": round(float(self.sp_tamano.GetValue()), 1),
            "negrita": self.chk_negrita.GetValue(),
            "color_texto": self._color_texto.valor(),
            "color_contorno": self._color_contorno.valor(),
            "ancho_contorno": int(self.sp_ancho.GetValue()),
            "color_fondo": self._color_fondo.valor(),
            "opacidad_fondo": int(self.sp_opacidad.GetValue()),
            "alineacion": self.cho_alineacion.GetValue(),
            "zona": self.cho_zona.GetValue(),
            "entrada": self.cho_entrada.GetValue(),
            "ms_entrada": int(round(self.sp_ms_entrada.GetValue())),
            "salida": self.cho_salida.GetValue(),
            "ms_salida": int(round(self.sp_ms_salida.GetValue())),
            "esquinas": ("redondeadas" if self.chk_esquinas.GetValue()
                         else "rectas"),
            "sombra": self.chk_sombra.GetValue(),
        }

    def _error(self):
        estilo = self.datos()
        error = estilos_aviso.validar_estilo(estilo, self._otros)
        if not error:
            return None
        return error, self._campo_del_error(estilo)

    def _confirmar(self):
        aviso = estilos_aviso.aviso_contraste(self.datos())
        if not aviso:
            return True
        return confirmar.preguntar(
            self,
            _("¿Quieres guardar el estilo de todos modos?") + "\n\n" + aviso,
            _("Guardar estilo del vídeo"), _("&Sí"), _("&No"),
            predeterminado_si=False)

    def _campo_del_error(self, estilo):
        """El primer campo que `validar_estilo` rechaza, en su mismo orden."""
        nombre = str(estilo.get("nombre", "")).strip()
        if not nombre or self._nombre_repetido(nombre):
            return self.txt_nombre
        if not 2 <= float(estilo.get("tamano", 0)) <= 15:
            return self.sp_tamano
        for control, clave in ((self.cho_color_texto, "color_texto"),
                               (self.cho_color_contorno, "color_contorno"),
                               (self.cho_color_fondo, "color_fondo")):
            if not estilos_aviso._COLOR_RE.fullmatch(estilo[clave]):
                return control
        if not 0 <= float(estilo.get("opacidad_fondo", 0)) <= 100:
            return self.sp_opacidad
        if not 100 <= float(estilo.get("ms_entrada", 0)) <= 1000:
            return self.sp_ms_entrada
        return self.sp_ms_salida

    def _nombre_repetido(self, nombre) -> bool:
        for referencia in estilos_aviso.FABRICA + tuple(self._otros):
            if referencia.get("clave") == self._clave:
                continue
            if (str(referencia.get("nombre", "")).strip().casefold()
                    == nombre.casefold()):
                return True
        return False


def abrir(padre, estilo=None, otros=()):
    """Abre el cuadro y devuelve el estilo, o None si se cancela."""
    return pedir(DialogoEstilo(padre, estilo, otros))
