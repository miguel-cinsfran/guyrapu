# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuadro Diseño de escena: elegir, ajustar, guardar y eliminar diseños.

No habla con OBS: devuelve el diseño elegido y la pestaña Fuentes lo aplica.
Guardar y eliminar sí escriben el archivo de diseños propios.
"""

from __future__ import annotations

import wx

from guyrapu.core.idioma import _, ngettext
from guyrapu.obs import (catalogo_disenos, disenos_fabrica, disenos_guardados,
                         disposiciones_propias)
from guyrapu.obs.disenos_escena import Diseno
from guyrapu.ui import filas_ajuste, formulario, paleta, tecla_escape, tema
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.ui.desplegable import crear, llenar
from guyrapu.ui.disenos_nombres import buscar_guardado as _buscar_guardado
from guyrapu.ui.disenos_nombres import pedir_nombre as _pedir_nombre
from guyrapu.ui.escena_disenos_listas import (
    seleccionar_fondo, seleccionar_fuente, seleccionar_valor, valor)
from guyrapu.ui.escena_disenos_opciones import (
    _ETIQUETAS_FONDO, _ETIQUETAS_LUGAR, _ETIQUETAS_LUGAR_VERTICAL,
    _OPCION_NINGUNO, _OPCIONES_AJUSTE, _OPCIONES_CHAT,
    _OPCIONES_CHAT_VERTICAL, _OPCIONES_ESQUINA, _OPCIONES_REPARTO,
    _OPCIONES_TAMANO)
from guyrapu.ui.preferencias_comun import (
    boton, fila_label, lista_con_nombre, mostrar_control, nombre_de_etiqueta)


class DisenoEscenaDialog(wx.Dialog):
    """Elige un diseño, ajusta cada lugar y devuelve el diseño armado."""

    def __init__(self, padre, fuentes, guardados, vertical=False,
                 disposiciones=()):
        super().__init__(padre, title=_("Aplicar diseño"),
                         name="DialogoDisenoEscena")
        self._fuentes = list(fuentes)
        self._guardados = list(guardados)
        self._disposiciones = list(disposiciones)
        self._vertical = vertical
        self._elegido = None
        self._nombres_fuente = [fuente.nombre for fuente in self._fuentes
                                if fuente.tipo != "chat"]
        self._lugares = {}
        self._opciones = {}
        self._tarjetas = ()
        self._panel = wx.Panel(self)
        self._contenido = wx.BoxSizer(wx.VERTICAL)
        self._crear_controles()
        self._rehacer_lista()
        self._cargar_diseno(0)
        formulario.ajustar_tamano(self, self._panel, self._contenido)
        paleta.pintar_ventana(self)
        ancho = self.GetClientSize().width + formulario.ENTRE_COLUMNAS
        self.SetMinSize((ancho, -1))
        self.SetClientSize((ancho, self.GetClientSize().height))
        self._panel.Layout()
        self.Centre()
        self.cho_diseno.SetFocus()

    def diseno_elegido(self):
        return self._elegido

    def _crear_controles(self):
        filas_ajuste.declarar(self._panel, margen=formulario.MARGEN)
        caja = self._contenido
        self._crear_diseno(caja)
        tarjeta, caja_fuentes = self._tarjeta(caja, _("Fuentes"))
        tabla = (_ETIQUETAS_LUGAR_VERTICAL if self._vertical
                 else _ETIQUETAS_LUGAR)
        for lugar in ("principal", "secundaria", "izquierda", "derecha"):
            self._crear_lugar(caja_fuentes, lugar, *tabla.get(
                lugar, _ETIQUETAS_LUGAR[lugar]))
        self.cho_esquina = self._opcion(
            caja_fuentes, "esquina", _("Es&quina:"), _OPCIONES_ESQUINA)
        self.cho_tamano = self._opcion(
            caja_fuentes, "tamano", _("&Tamaño:"), _OPCIONES_TAMANO)
        self.cho_reparto = self._opcion(
            caja_fuentes, "reparto", _("Re&parto:"), _OPCIONES_REPARTO)
        fondo, caja_fondo = self._tarjeta(caja, _("Fondo y chat"))
        self._crear_lugar(
            caja_fondo, "fondo", *_ETIQUETAS_FONDO,
            [_(_OPCION_NINGUNO)] + self._nombres_fuente)
        self.cho_chat = self._opcion(
            caja_fondo, "chat", _("&Chat:"),
            _OPCIONES_CHAT_VERTICAL if self._vertical else _OPCIONES_CHAT)
        self.cho_esquina_chat = self._opcion(
            caja_fondo, "esquina_chat", _("Esquina del c&hat:"),
            _OPCIONES_ESQUINA)
        self._tarjetas = (tarjeta, fondo)
        self._crear_botones(caja)
        self.cho_diseno.Bind(wx.EVT_CHOICE, self._al_elegir_diseno)
        self.cho_chat.Bind(wx.EVT_CHOICE, self._al_cambiar_chat)
        self.btn_aplicar.Bind(wx.EVT_BUTTON, self._al_aplicar)
        self.btn_guardar.Bind(wx.EVT_BUTTON, self._al_guardar)
        self.btn_eliminar.Bind(wx.EVT_BUTTON, self._al_eliminar)
        self.btn_cancelar.Bind(wx.EVT_BUTTON, self._al_cancelar)
        self.Bind(wx.EVT_CHAR_HOOK, self._al_tecla)

    def _crear_diseno(self, caja):
        diseno = wx.BoxSizer(wx.VERTICAL)
        caja.Add(diseno, 0, wx.EXPAND)
        self.cho_diseno = lista_con_nombre(self._panel, _("&Diseño:"))
        self.rotulo_diseno = fila_label(self._panel, _("&Diseño:"))
        formulario.agregar_fila(diseno, self.rotulo_diseno, self.cho_diseno)
        self.nota_disposicion = wx.StaticText(self._panel, label=_(
            "Pone cada fuente como estaba al guardar la disposición."))
        formulario.agregar_nota(diseno, self.nota_disposicion)

    def _tarjeta(self, caja, titulo):
        """La tarjeta que se muestra o se oculta y el sizer de sus controles."""
        tarjeta = wx.BoxSizer(wx.VERTICAL)
        caja.Add(tarjeta, 0, wx.EXPAND | wx.TOP,
                 formulario.HUECO_TRAS_SUPERFICIE)
        return tarjeta, formulario.agregar_seccion(
            tarjeta, self._panel, titulo)

    def _crear_lugar(self, caja, lugar, etiqueta, nombre_ajuste,
                     nombres=None):
        etiqueta = _(etiqueta)
        nombre_ajuste = _(nombre_ajuste)
        rotulo = fila_label(self._panel, etiqueta)
        control = lista_con_nombre(
            self._panel, etiqueta,
            self._nombres_fuente if nombres is None else nombres)
        formulario.agregar_fila(caja, rotulo, control)
        rotulo_ajuste = fila_label(self._panel, f"{nombre_ajuste}:")
        ajuste = crear(
            self._panel, nombre_ajuste,
            [_(texto) for _valor, texto in _OPCIONES_AJUSTE])
        formulario.agregar_fila(caja, rotulo_ajuste, ajuste)
        setattr(self, "cho_" + lugar, control)
        setattr(self, "cho_ajuste_" + lugar, ajuste)
        self._lugares[lugar] = (rotulo, control, rotulo_ajuste, ajuste)

    def _opcion(self, caja, clave, etiqueta, opciones):
        rotulo = fila_label(self._panel, etiqueta)
        control = lista_con_nombre(
            self._panel, etiqueta, [_(texto) for _valor, texto in opciones])
        formulario.agregar_fila(caja, rotulo, control)
        self._opciones[clave] = (rotulo, control)
        return control

    def _crear_botones(self, caja):
        for nombre, etiqueta, identificador in (
                ("btn_guardar", _("&Guardar como…"), wx.ID_ANY),
                ("btn_eliminar", _("Eli&minar"), wx.ID_ANY),
                ("btn_aplicar", _("&Aplicar"), wx.ID_OK),
                ("btn_cancelar", _("Cance&lar"), wx.ID_CANCEL)):
            setattr(self, nombre, boton(
                self._panel, etiqueta, nombre_de_etiqueta(etiqueta),
                identificador))
        tema.boton_peligro(self.btn_eliminar)
        self.btn_aplicar.SetDefault()
        formulario.agregar_pie(
            caja, [self.btn_aplicar, self.btn_cancelar],
            aparte=[self.btn_guardar, self.btn_eliminar])

    def _rehacer_lista(self):
        self._entradas = catalogo_disenos.entradas(
            guardados=self._guardados, disposiciones=self._disposiciones)
        nombres = [entrada.etiqueta for entrada in self._entradas]
        llenar(self.cho_diseno, nombres)
        if nombres:
            self.cho_diseno.SetSelection(0)

    def _cargar_diseno(self, indice):
        if not 0 <= indice < len(self._entradas):
            return
        entrada = self._entradas[indice]
        if entrada.tipo == catalogo_disenos.DISPOSICION:
            self._clase = None
        else:
            diseno = catalogo_disenos.completar(entrada, self._fuentes)
            self._clase = diseno.clase
            self._poner_en_controles(diseno)
        self._actualizar_visibilidad()

    def _poner_en_controles(self, diseno):
        for lugar, grupo in self._lugares.items():
            if lugar == "fondo":
                continue
            nombre = getattr(diseno, lugar, "")
            seleccionar_fuente(grupo[1], nombre)
            seleccionar_valor(
                grupo[3], diseno.modos.get(nombre, ""), _OPCIONES_AJUSTE)
        seleccionar_fondo(self.cho_fondo, diseno.fondo)
        seleccionar_valor(
            self.cho_ajuste_fondo, diseno.modo_fondo, _OPCIONES_AJUSTE)
        seleccionar_valor(self.cho_esquina, diseno.esquina, _OPCIONES_ESQUINA)
        seleccionar_valor(self.cho_tamano, diseno.tamano, _OPCIONES_TAMANO)
        seleccionar_valor(
            self.cho_reparto, diseno.proporcion, _OPCIONES_REPARTO)
        seleccionar_valor(self.cho_chat, diseno.chat, _OPCIONES_CHAT)
        seleccionar_valor(
            self.cho_esquina_chat, diseno.esquina_chat, _OPCIONES_ESQUINA)

    def _actualizar_visibilidad(self):
        lugares = disenos_fabrica.lugares(self._clase)
        for tarjeta in self._tarjetas:
            self._contenido.Show(tarjeta, self._clase is not None,
                                 recursive=True)
        for nombre, grupo in self._lugares.items():
            visible = self._clase is not None and (
                nombre == "fondo" or nombre in lugares)
            self._mostrar_fila(grupo[0], grupo[1], visible)
            self._mostrar_fila(grupo[2], grupo[3], visible)
        imagen = self._clase == "imagen_en_imagen"
        self._mostrar_opcion("esquina", imagen)
        self._mostrar_opcion("tamano", imagen)
        self._mostrar_opcion("reparto", self._clase == "dividida")
        self._mostrar_opcion("chat", self._clase is not None)
        self._mostrar_opcion("esquina_chat", self._clase is not None and valor(
            self.cho_chat, _OPCIONES_CHAT) == "superpuesto")
        self.nota_disposicion.Show(self._clase is None)
        formulario.ajustar_alto(self, self._panel, self._contenido)

    def _mostrar_fila(self, rotulo, control, visible):
        for ventana in (rotulo, control):
            mostrar_control(ventana, visible, self.cho_diseno)
        filas_ajuste.actualizar(self._panel)

    def _mostrar_opcion(self, clave, visible):
        rotulo, control = self._opciones[clave]
        self._mostrar_fila(rotulo, control, visible)

    def _nombre_visible(self, indice):
        if not 0 <= indice < len(self._entradas):
            return ""
        return self._entradas[indice].nombre

    def _diseno_actual(self):
        valores = {"principal": "", "secundaria": "", "izquierda": "",
                   "derecha": ""}
        modos = {}
        for lugar in disenos_fabrica.lugares(self._clase):
            control = self._lugares[lugar][1]
            nombre = control.GetStringSelection()
            valores[lugar] = nombre
            if nombre:
                modos[nombre] = valor(
                    self._lugares[lugar][3], _OPCIONES_AJUSTE)
        fondo = self.cho_fondo.GetStringSelection()
        if self.cho_fondo.GetSelection() <= 0:
            fondo = ""
        modo_fondo = (
            valor(self.cho_ajuste_fondo, _OPCIONES_AJUSTE) if fondo else "")
        return Diseno(
            clase=self._clase,
            **valores,
            esquina=(valor(self.cho_esquina, _OPCIONES_ESQUINA)
                     if self._clase == "imagen_en_imagen"
                     else "inferior-derecha"),
            tamano=(valor(self.cho_tamano, _OPCIONES_TAMANO)
                    if self._clase == "imagen_en_imagen" else "mediana"),
            proporcion=(valor(self.cho_reparto, _OPCIONES_REPARTO)
                        if self._clase == "dividida" else "mitades"),
            chat=valor(self.cho_chat, _OPCIONES_CHAT),
            esquina_chat=valor(self.cho_esquina_chat, _OPCIONES_ESQUINA),
            modos=modos, fondo=fondo, modo_fondo=modo_fondo)

    def _al_elegir_diseno(self, _event):
        indice = self.cho_diseno.GetSelection()
        self._cargar_diseno(indice)
        aviso = self._aviso_de_fuentes(indice)
        if aviso is not None:
            anunciar(aviso)

    def _aviso_de_fuentes(self, indice):
        if not 0 <= indice < len(self._entradas):
            return None
        entrada = self._entradas[indice]
        if entrada.tipo == catalogo_disenos.DISPOSICION:
            return None
        nombre = entrada.nombre
        clase = entrada.diseno.clase
        if not disenos_fabrica.faltan_fuentes(clase, self._fuentes):
            return None
        pedidas = len(disenos_fabrica.lugares(clase))
        presentes = sum(1 for fuente in self._fuentes
                        if fuente.tipo != "chat")
        texto = ngettext("una fuente", "{n} fuentes", pedidas).format(
            n=pedidas)
        if presentes == 0:
            return _("{diseno} necesita {pedidas} y esta escena no tiene "
                     "ninguna. Agrega una con Agregar fuente.").format(
                         diseno=nombre, pedidas=texto)
        return _("{diseno} necesita {pedidas} y esta escena tiene {m}. "
                 "Agrega otra con Agregar fuente.").format(
                     diseno=nombre, pedidas=texto, m=presentes)

    def _al_cambiar_chat(self, event):
        self._actualizar_visibilidad()
        event.Skip()

    def _al_aplicar(self, _event):
        indice = self.cho_diseno.GetSelection()
        entrada = self._entradas[indice] if indice >= 0 else None
        if entrada is not None and entrada.tipo == catalogo_disenos.DISPOSICION:
            self._elegido = entrada
            self.EndModal(wx.ID_OK)
            return
        aviso = self._aviso_de_fuentes(indice)
        if aviso is not None:
            anunciar(aviso)
            return
        diseno = self._diseno_actual()
        problema = disenos_fabrica.motivo_para_no_aplicar(
            diseno, self._fuentes, self._vertical)
        if problema is not None:
            lugar, texto = problema
            anunciar(texto)
            self._enfocar(lugar)
            return
        if diseno.fondo and diseno.fondo in (
                diseno.principal, diseno.secundaria,
                diseno.izquierda, diseno.derecha):
            anunciar(_("{fuente} está en dos lugares. Elige otra.").format(
                fuente=diseno.fondo))
            self._enfocar("fondo")
            return
        self._elegido = (
            self._nombre_visible(self.cho_diseno.GetSelection()), diseno)
        self.EndModal(wx.ID_OK)

    def _al_guardar(self, _event):
        indice = self.cho_diseno.GetSelection()
        if (0 <= indice < len(self._entradas)
                and self._entradas[indice].tipo == catalogo_disenos.DISPOSICION):
            anunciar(_("Para guardar una disposición, usa Guardar disposición…, "
                       "en la página Escena."))
            return
        nombre = _pedir_nombre(self, self._nombre_visible(indice))
        if nombre is None:
            return
        nombre = nombre.strip()
        if not nombre:
            return
        if catalogo_disenos.es_nombre_de_fabrica(nombre):
            anunciar(_("Ese nombre es de un diseño de fábrica. Elige otro."))
            return
        diseno = self._diseno_actual()
        self._guardados = disenos_guardados.guardar_diseno(nombre, diseno)
        self._rehacer_lista()
        guardado = _buscar_guardado(self._guardados, nombre)
        if guardado is None:
            guardado = len(self._guardados) - 1
        self.cho_diseno.SetSelection(len(disenos_fabrica.FABRICA) + guardado)
        self._clase = diseno.clase
        self._actualizar_visibilidad()
        anunciar(_("Diseño guardado: {nombre}").format(
            nombre=self._guardados[guardado][0]))

    def _al_eliminar(self, _event):
        if not 0 <= self.cho_diseno.GetSelection() < len(self._entradas):
            return
        entrada = self._entradas[self.cho_diseno.GetSelection()]
        if entrada.tipo == catalogo_disenos.FABRICA:
            anunciar(_("Los diseños de fábrica no se eliminan."))
            return
        if entrada.tipo == catalogo_disenos.DISPOSICION:
            self._disposiciones = disposiciones_propias.borrar(entrada.nombre)
            aviso = _("Disposición eliminada: {nombre}.")
        else:
            self._guardados = disenos_guardados.eliminar_diseno(entrada.nombre)
            aviso = _("Diseño eliminado: {nombre}")
        self._rehacer_lista()
        self.cho_diseno.SetSelection(0)
        self._cargar_diseno(0)
        anunciar(aviso.format(nombre=entrada.nombre))

    def _al_cancelar(self, _event):
        self.EndModal(wx.ID_CANCEL)

    def _al_tecla(self, event):
        tecla_escape.cancelar_si_escape(self, event)

    def _enfocar(self, lugar):
        self._lugares[lugar][1].SetFocus()


def pedir_diseno(padre, fuentes, guardados, vertical=False, disposiciones=()):
    """Abre el cuadro y devuelve el diseño o la disposición, o None."""
    dialogo = DisenoEscenaDialog(padre, fuentes, guardados, vertical,
                                 disposiciones)
    try:
        if dialogo.ShowModal() == wx.ID_OK:
            return dialogo.diseno_elegido()
        return None
    finally:
        dialogo.Destroy()
