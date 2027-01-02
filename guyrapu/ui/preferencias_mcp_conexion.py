# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Lista de aplicaciones de IA, su estado y cómo conectar Guyrapu.

Dueña de la lista, del texto que dice cómo está cada aplicación, del botón que
agrega o elimina Guyrapu y de Copiar configuración. La página Aplicaciones de
IA la compone por dentro y reexporta sus controles.
"""

from __future__ import annotations

import wx

from guyrapu.core import diagnostico
from guyrapu.core import paths
from guyrapu.core.idioma import _
from guyrapu.mcp import clientes
from guyrapu.mcp import clientes_equipo
from guyrapu.ui import confirmar
from guyrapu.ui import explicacion, formulario
from guyrapu.ui.accesibilidad import anunciar_con_sonido, nombre_accesible
from guyrapu.ui.gui import copiar_al_portapapeles
from guyrapu.ui.preferencias_comun import (
    fila_label, lista_con_nombre, nombre_de_etiqueta)
from guyrapu.ui.skin import campos
from guyrapu.ui.tema import _tc
from guyrapu.voice import sound_player as _snd


class ConexionMCP:
    """Lista de aplicaciones, su estado, agregar o eliminar y copiar."""

    def __init__(self, marcar_permiso, frase_permiso):
        self._marcar_permiso = marcar_permiso
        self._frase_permiso = frase_permiso
        self._vivo = True
        self._en_curso = False
        self._presentes = set()
        self._panel = None

    def crear(self, p, vs, crear_registro=None):
        self._panel = p
        p.Bind(wx.EVT_WINDOW_DESTROY, self._al_destruir)
        conexion = formulario.agregar_seccion(vs, p, _("Conexión"))
        rotulo = fila_label(p, _("&Aplicación de IA:"))
        self.cho_mcp_cliente = lista_con_nombre(
            p, _("&Aplicación de IA:"),
            [_(cliente.nombre) for cliente in clientes.CLIENTES])
        _tc(self.cho_mcp_cliente)
        self._presentes = set(clientes_equipo.presentes())
        self.cho_mcp_cliente.SetSelection(self._indice_inicial())
        self.cho_mcp_cliente.Bind(wx.EVT_CHOICE, self._al_elegir_aplicacion)
        self.lbl_estado = explicacion.ayuda(p, name="EstadoAplicacionIA")
        self.btn_accion = wx.Button(
            p, label=_("Agregar G&uyrapu"),
            name=nombre_de_etiqueta(_("Agregar G&uyrapu")))
        self.btn_accion.Bind(wx.EVT_BUTTON, self._on_accion)
        # El estado y el botón comparten renglón bajo el desplegable: así no
        # hay raya entre ellos ni una fila más en la tarjeta.
        estado_y_accion = wx.BoxSizer(wx.HORIZONTAL)
        estado_y_accion.Add(self.lbl_estado, 1, wx.ALIGN_CENTER_VERTICAL)
        estado_y_accion.Add(self.btn_accion, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT,
                            formulario.ENTRE_BOTONES_SUELTOS)
        formulario.agregar_fila(conexion, rotulo, explicacion.columna_con_ayuda(
            self.cho_mcp_cliente, estado_y_accion))

        rotulo_copiar = fila_label(p, _("Otra aplicación:"))
        self.btn_mcp_copiar = wx.Button(
            p, label=_("Copiar con&figuración"),
            name=nombre_de_etiqueta(_("Copiar con&figuración")))
        self.btn_mcp_copiar.Bind(wx.EVT_BUTTON, self._on_copiar)
        if crear_registro is None:
            # El asistente no tiene alto para la explicación.
            formulario.agregar_fila(conexion, rotulo_copiar, self.btn_mcp_copiar)
        else:
            ayuda_copiar = explicacion.ayuda(p, _(
                "Pega la configuración en los ajustes de esa aplicación."))
            formulario.agregar_fila(conexion, rotulo_copiar,
                                    explicacion.columna_con_ayuda(
                                        self.btn_mcp_copiar, ayuda_copiar))
            rotulo_registro = fila_label(p, _("Pedidos recibidos:"))
            registro = crear_registro(p)
            ayuda_registro = explicacion.ayuda(p, _(
                "Lo que las aplicaciones de IA le pidieron a Guyrapu."))
            formulario.agregar_fila(conexion, rotulo_registro,
                                    explicacion.columna_con_ayuda(
                                        registro, ayuda_registro))
        self._refrescar()

    def _indice_inicial(self):
        for indice, cliente in enumerate(clientes.CLIENTES):
            if ((cliente.por_orden or cliente.por_archivo)
                    and cliente.id in self._presentes):
                return indice
        return 0

    def cliente_elegido(self):
        indice = self.cho_mcp_cliente.GetSelection()
        if 0 <= indice < len(clientes.CLIENTES):
            return clientes.CLIENTES[indice]
        return clientes.CLIENTES[0]

    def _leer_estado(self, cliente):
        if cliente.id == "otra":
            return "otra", _(
                "Copia la configuración y pégala en esa aplicación.")
        if cliente.id not in self._presentes:
            return "no_encontrada", _("No se encontró en este equipo.")
        resultado = clientes_equipo.estado(cliente.id)
        textos = {
            clientes.CON_ESTA_ORDEN: _("Guyrapu está agregado."),
            clientes.SIN_AGREGAR: _("Guyrapu no está agregado."),
            clientes.CON_OTRA_ORDEN: _(
                "Guyrapu está agregado con otra ubicación. Agrégalo de nuevo "
                "para actualizarla."),
        }
        return resultado.codigo, textos.get(resultado.codigo, resultado.texto)

    def _refrescar(self, anunciar_estado=False):
        cliente = self.cliente_elegido()
        codigo, texto = self._leer_estado(cliente)
        explicacion.poner_ayuda(self.lbl_estado, texto)
        campos.medir_rotulo(self.lbl_estado)
        self._panel.Layout()
        base = nombre_de_etiqueta(_("&Aplicación de IA:"))
        estado = texto[:-1] if texto.endswith(".") else texto
        if estado and not estado.startswith("Guyrapu"):
            estado = estado[:1].lower() + estado[1:]
        nombre_accesible(self.cho_mcp_cliente,
                         f"{base}, {estado}" if estado else base)
        rotulo = (_("Eliminar G&uyrapu")
                  if codigo == clientes.CON_ESTA_ORDEN
                  else _("Agregar G&uyrapu"))
        self.btn_accion.SetLabel(rotulo)
        nombre_accesible(self.btn_accion, nombre_de_etiqueta(rotulo))
        if anunciar_estado:
            anunciar_con_sonido(texto)
        return codigo, texto

    def _al_elegir_aplicacion(self, event):
        self._refrescar(anunciar_estado=True)
        event.Skip()

    def _on_accion(self, event):
        if self._en_curso:
            return
        cliente = self.cliente_elegido()
        codigo, texto = self._refrescar()
        if codigo in ("otra", "no_encontrada"):
            anunciar_con_sonido(texto, "aviso")
            return
        if codigo == clientes.CON_ESTA_ORDEN:
            if not self._confirmar_eliminar(cliente):
                self.btn_accion.SetFocus()
                return
            accion = "quitar"
        else:
            accion = "agregar"
        self._iniciar(accion, cliente)

    def _confirmar_eliminar(self, cliente):
        nombre = _(cliente.nombre)
        return confirmar.preguntar(
            self._panel,
            _("¿Eliminar Guyrapu de {nombre}? {nombre} deja de poder usarlo."
              ).format(nombre=nombre),
            _("Eliminar Guyrapu"), _("&Eliminar"), _("&Cancelar"),
            predeterminado_si=False, peligro=True)

    def _iniciar(self, accion, cliente):
        self._en_curso = True
        _snd.reproducir("espera")

        def trabajo():
            resultado = self._ejecutar(accion, cliente)
            try:
                wx.CallAfter(self._al_terminar, accion, resultado)
            except RuntimeError:
                pass

        diagnostico.crear_hilo(trabajo, "ConexionAplicacionIA").start()

    @staticmethod
    def _ejecutar(accion, cliente):
        if accion == "agregar":
            return clientes_equipo.agregar(cliente.id)
        return clientes_equipo.quitar(cliente.id)

    def _al_terminar(self, accion, resultado):
        self._en_curso = False
        sonido = "listo" if resultado.ok else "error"
        if not self._vivo:
            anunciar_con_sonido(resultado.texto, sonido)
            return
        texto = resultado.texto
        if accion == "agregar" and resultado.ok and self._marcar_permiso():
            texto = " ".join((texto, self._frase_permiso))
        anunciar_con_sonido(texto, sonido)
        self._refrescar()

    def _on_copiar(self, event):
        cliente = self.cliente_elegido()
        texto = clientes.configuracion(
            cliente.id, paths.orden_de_la_app() + ["--mcp"])
        copiar_al_portapapeles(texto)
        anunciar_con_sonido(_(cliente.indicacion), "listo")

    def _al_destruir(self, event):
        if event.GetEventObject() is self._panel:
            self._vivo = False
        event.Skip()
