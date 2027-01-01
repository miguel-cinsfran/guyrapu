# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Página Inteligencia artificial del diálogo de Preferencias.

Dueña de sus controles y de su estado. El diálogo la construye por
composición. La clave del proveedor elegido vive en el Administrador de
credenciales y nunca en config.ini; los valores de la sección [ia] se suman
con `ajustes_ia.cambios` a la escritura única del diálogo.
"""

from __future__ import annotations

import wx

from guyrapu.ai import ajustes_ia
from guyrapu.ai import catalogo
from guyrapu.ai import conversacion
from guyrapu.ai import opciones_ia
from guyrapu.ai import proveedores
from guyrapu.ai import sondeo_gratis
from guyrapu.core import diagnostico
from guyrapu.core import paths
from guyrapu.core.idioma import _
from guyrapu.ui import formulario, preferencias_comun
from guyrapu.ui.accesibilidad import (ContadorAccesible, anunciar,
                                      nombre_accesible)
from guyrapu.ui.espera_sonora import EsperaSonora
from guyrapu.ui.tema import _T, _pintar, _tc
from guyrapu.ui.preferencias_comun import (
    EleccionTexto, crear_panel, lista_con_nombre, fila_label)
from guyrapu.ui.preferencias_ia_clave import SeccionClaveIA
from guyrapu.ui.preferencias_ia_lista import ActualizacionModelosIA
from guyrapu.ui.prueba_clave_ia import PruebaClaveIA

logger = diagnostico.obtener_logger(__name__)


# (atributo del control, sección, clave): los ocho pares de [ia] que
# edita esta página. `tests/test_coherencia.py` los cuenta como pares
# con control; `privacidad_aceptada` queda fuera.
OPCIONES_IA = (
    ("cho_ia_proveedor", "ia", "proveedor"),
    ("txt_ia_direccion", "ia", "direccion"),
    ("cho_ia_modelo", "ia", "modelo"),
    ("txt_ia_pregunta", "ia", "pregunta"),
    ("cho_ia_largo", "ia", "largo"),
    ("sp_ia_tiempo", "ia", "tiempo_espera"),
    ("chk_ia_gratis", "ia", "solo_gratis"),
    ("chk_ia_analizando", "ia", "decir_analizando"),
)


class PaginaIA:
    """Página Inteligencia artificial: proveedor, clave, modelo, pregunta, largo y espera."""

    def __init__(self, ventana, ruta):
        self._ventana = ventana
        self._ruta = ruta
        self._espera = EsperaSonora(ventana)

    def construir(self, parent):
        p = crear_panel(parent, "PagIA")
        self._pag_ia_panel = p
        vs = wx.BoxSizer(wx.VERTICAL)
        self._ia_leer_estado()
        servicio = formulario.agregar_seccion(vs, p, _("Servicio"))
        self._ia_proveedor(p, servicio)
        self._ia_clave(p, servicio)
        modelo = formulario.agregar_seccion(vs, p, _("Modelo"))
        self._ia_modelo(p, modelo)
        self.ia_lista = ActualizacionModelosIA(
            self.btn_ia_actualizar, self._ia_proveedor_actual,
            self._ia_lista_recibida,
            lambda: opciones_ia.modelo_elegido(
                self._ia_id_en_lista(), self.txt_ia_otro.GetValue()))
        respuestas = formulario.agregar_seccion(vs, p, _("Respuestas"))
        self._ia_pregunta(p, respuestas)
        self._ia_largo(p, respuestas)
        self._ia_mostrar_condicionales()
        self._ia_pintar_campos()
        formulario.armar_pagina(p, vs)
        return p

    def _ia_pintar_campos(self):
        # Los campos llevan el fondo de la paleta como en las demás páginas.
        _tc(self.cho_ia_proveedor)
        _tc(self.txt_ia_direccion)
        _tc(self.cho_ia_modelo)
        _tc(self.txt_ia_otro)
        _tc(self.txt_ia_pregunta)
        _tc(self.cho_ia_largo)
        _tc(self.sp_ia_tiempo)

    def _ia_leer_estado(self):
        self._ia_ajustes = ajustes_ia.leer(self._ruta)
        self._ia_muestra = catalogo.cargar(
            paths.catalogo_ia(), paths.catalogo_ia_empaquetado())
        self._ia_modelos_ids = []

    def _ia_proveedor(self, p, vs):
        rotulo = fila_label(p, _("&Proveedor:"))
        self.cho_ia_proveedor = lista_con_nombre(
            p, _("&Proveedor:"),
            [_(pr.nombre) for pr in proveedores.PROVEEDORES])
        actual = proveedores.por_id(self._ia_ajustes.proveedor)
        if actual is None:
            actual = proveedores.PROVEEDORES[0]
        self.cho_ia_proveedor.SetSelection(
            proveedores.PROVEEDORES.index(actual))
        formulario.agregar_fila(vs, rotulo, self.cho_ia_proveedor)
        self.cho_ia_proveedor.Bind(wx.EVT_CHOICE, self._on_ia_proveedor)
        self._ia_lbl_direccion = fila_label(
            p, _("&Dirección del servicio:"))
        self.txt_ia_direccion = wx.TextCtrl(
            p, value=self._ia_ajustes.direccion, name="DireccionIA")
        formulario.agregar_fila(vs, self._ia_lbl_direccion,
                                self.txt_ia_direccion)
        self._ia_leer_marcas()

    def _ia_leer_marcas(self):
        self._ia_marcas = sondeo_gratis.leer(
            paths.gratis_ia(), self._ia_proveedor_actual().id)

    def _ia_clave(self, p, vs):
        self.ia_clave = SeccionClaveIA(
            self._ia_proveedor_actual, self._ia_clave_cambiada,
            guardar_propio=False)
        self.ia_clave.construir(p, vs)
        self.btn_ia_probar_clave = self.ia_clave.btn_probar
        self.btn_ia_probar_clave.Bind(
            wx.EVT_BUTTON, self._on_ia_probar_clave)
        self._prueba_clave = PruebaClaveIA(
            self._ventana, self.btn_ia_probar_clave, _("Compro&bar clave"),
            self._espera, self.ia_clave, self._ia_ajustes_de_controles,
            lambda: self._ia_muestra, anunciar=lambda texto: anunciar(texto))
        self.ia_obtener = self.ia_clave.crear_boton_obtener(p)

    def _ia_modelo(self, p, vs):
        rotulo = fila_label(p, _("&Modelo:"))
        self.cho_ia_modelo = lista_con_nombre(p, _("&Modelo:"))
        self.cho_ia_modelo.Bind(wx.EVT_CHOICE, self._on_ia_modelo)
        self.btn_ia_actualizar = wx.Button(p, label=_("&Actualizar lista de modelos"),
                                           name="ActualizarModelosIA")
        # La ayuda va apilada bajo el desplegable, en su misma fila: así no
        # hay raya entre las dos ni un renglón de más cuando está vacía.
        self.lbl_ia_aviso = wx.StaticText(p, label="", name="AvisoModeloIA")
        _pintar(self.lbl_ia_aviso, fg=_T.dim)
        campo = wx.BoxSizer(wx.VERTICAL)
        campo.Add(self.cho_ia_modelo, 0, wx.EXPAND)
        campo.Add(self.lbl_ia_aviso, 0, wx.EXPAND | wx.TOP,
                  formulario.ETIQUETA_A_CONTROL)
        formulario.agregar_fila(vs, rotulo, campo)
        formulario.agregar_fila(vs, None, self.btn_ia_actualizar,
                                expandir=False, dentro=True)
        self.chk_ia_gratis = wx.CheckBox(p, label=_("Solo gra&tuitos"), name="SoloGratuitosIA")
        self.chk_ia_gratis.SetValue(bool(self._ia_ajustes.solo_gratis))
        self.chk_ia_gratis.Bind(wx.EVT_CHECKBOX, self._on_ia_gratis)
        formulario.agregar_casillas(vs, (self.chk_ia_gratis,))
        rotulo = fila_label(p, _("&Otro modelo:"))
        self.txt_ia_otro = wx.TextCtrl(p, value="", name="OtroModeloIA")
        formulario.agregar_fila(vs, rotulo, self.txt_ia_otro)
        self.txt_ia_otro.Bind(wx.EVT_TEXT, self._on_ia_otro)
        filas = self._ia_filas()
        id_lista, texto_otro = opciones_ia.separar_modelo_guardado(
            self._ia_ajustes.modelo, filas)
        self.txt_ia_otro.ChangeValue(texto_otro)
        self._ia_mostrar_filas(filas, id_lista)
        self._ia_actualizar_aviso()

    def _ia_pregunta(self, p, vs):
        rotulo = fila_label(p, _("&Instrucción para las capturas:"))
        self.txt_ia_pregunta = wx.TextCtrl(
            p, value=self._ia_ajustes.pregunta, style=wx.TE_MULTILINE,
            name="PreguntaIA")
        self.txt_ia_pregunta.SetMinSize(
            (-1, 4 * self.txt_ia_pregunta.GetCharHeight() + 12))
        campo = wx.BoxSizer(wx.VERTICAL)
        campo.Add(self.txt_ia_pregunta, 0, wx.EXPAND)
        formulario.agregar_fila(vs, rotulo, campo, apilada=True)
        self.btn_ia_restaurar = wx.Button(
            p, label=_("Restablecer instrucció&n"), name="RestablecerPreguntaIA")
        fila = wx.BoxSizer(wx.HORIZONTAL)
        fila.AddStretchSpacer(1)
        fila.Add(self.btn_ia_restaurar, 0)
        fila._sin_sangria = True
        formulario.agregar_fila(vs, None, fila, dentro=True)
        self.btn_ia_restaurar.Bind(wx.EVT_BUTTON, self._on_ia_restaurar)

    def _ia_largo(self, p, vs):
        rotulo = fila_label(p, _("E&xtensión de la respuesta:"))
        # Traductores: largo de la respuesta de la IA.
        self.cho_ia_largo = EleccionTexto(
            p, (("corta", _("Corta")), ("media", _("Media")), ("larga", _("Larga"))),
            normalizar=lambda v: v if v in ajustes_ia.LARGOS else "media",
            name="LargoIA")
        self.cho_ia_largo.SetValue(self._ia_ajustes.largo)
        formulario.agregar_fila(vs, rotulo, self.cho_ia_largo)
        rotulo = fila_label(p, _("Tiempo de e&spera en segundos:"))
        self.sp_ia_tiempo = ContadorAccesible(
            p, min=ajustes_ia.TIEMPO_MINIMO, max=ajustes_ia.TIEMPO_MAXIMO,
            name="TiempoIA")
        self.sp_ia_tiempo.SetValue(self._ia_ajustes.tiempo_espera)
        formulario.agregar_fila(vs, rotulo, self.sp_ia_tiempo, numerico=True)
        self.chk_ia_analizando = wx.CheckBox(
            p, label=_("Anunciar «Anali&zando» mientras espera"),
            name="DecirAnalizandoIA")
        self.chk_ia_analizando.SetValue(
            bool(self._ia_ajustes.decir_analizando))
        formulario.agregar_casillas(vs, (self.chk_ia_analizando,))

    def _ia_proveedor_actual(self):
        i = self.cho_ia_proveedor.GetSelection()
        if 0 <= i < len(proveedores.PROVEEDORES):
            return proveedores.PROVEEDORES[i]
        return proveedores.PROVEEDORES[0]

    def _ia_id_en_lista(self):
        i = self.cho_ia_modelo.GetSelection()
        if 0 <= i < len(self._ia_modelos_ids):
            return self._ia_modelos_ids[i]
        return ""

    def _ia_filas(self):
        return opciones_ia.filas_modelos(
            self._ia_muestra, self._ia_proveedor_actual(),
            self.chk_ia_gratis.GetValue(), self._ia_marcas)

    def _ia_mostrar_filas(self, filas, elegir):
        self._ia_modelos_ids = [ident for ident, _et in filas]
        if filas:
            textos = [et for _ident, et in filas]
        else:
            # Habilitado a propósito: uno deshabilitado sale del Tab y el
            # lector no lo dice. No es un modelo: `modelo_elegido` lo ignora.
            textos = [_(opciones_ia.TEXTO_SIN_MODELOS)]
        preferencias_comun.llenar_lista(self.cho_ia_modelo, textos)
        if elegir in self._ia_modelos_ids:
            self.cho_ia_modelo.SetSelection(
                self._ia_modelos_ids.index(elegir))
        elif filas:
            self.cho_ia_modelo.SetSelection(wx.NOT_FOUND)
        else:
            self.cho_ia_modelo.SetSelection(0)

    def _ia_refrescar_modelos(self):
        self._ia_mostrar_filas(self._ia_filas(), self._ia_id_en_lista())

    def _ia_modelo_actual(self):
        proveedor = self._ia_proveedor_actual()
        if proveedor.id_catalogo is None:
            return None
        elegido = (self.txt_ia_otro.GetValue() or "").strip()
        if not elegido:
            elegido = self._ia_id_en_lista()
        if not elegido:
            return None
        for modelo in catalogo.modelos(
                self._ia_muestra, proveedor.id_catalogo):
            if modelo.id == elegido:
                return modelo
        return None

    def _ia_actualizar_aviso(self):
        nombre = preferencias_comun.nombre_de_etiqueta(_("&Modelo:"))
        if self._ia_modelos_ids:
            texto = opciones_ia.aviso_de_modelo(self._ia_modelo_actual())
        else:
            texto = _(opciones_ia.TEXTO_AYUDA_SIN_MODELOS)
            nombre = f"{nombre}. {texto}"
        self.lbl_ia_aviso.SetLabel(texto)
        # Vacío no ocupa lugar: el aviso no está en el Tab y ocultarlo no
        # cambia lo que recorre el lector.
        self.lbl_ia_aviso.Show(bool(texto))
        nombre_accesible(self.cho_ia_modelo, nombre)
        panel = getattr(self, "_pag_ia_panel", None)
        if panel is not None:
            panel.Layout()

    def _ia_mostrar_condicionales(self):
        proveedor = self._ia_proveedor_actual()
        self._ia_lbl_direccion.Show(proveedor.pide_direccion)
        self.txt_ia_direccion.Show(proveedor.pide_direccion)
        self.chk_ia_gratis.Show(
            not proveedor.gratis_por_clave or bool(self._ia_marcas))
        panel = getattr(self, "_pag_ia_panel", None)
        if panel is not None:
            panel.Layout()

    def _on_ia_proveedor(self, event):
        # Sin anunciar: el lector ya lee el valor del combinado.
        self._ia_leer_marcas()
        self._ia_mostrar_condicionales()
        self._ia_refrescar_modelos()
        self._ia_actualizar_aviso()
        self.ia_clave.actualizar()

    def _ia_clave_cambiada(self):
        proveedor = self._ia_proveedor_actual()
        try:
            sondeo_gratis.olvidar(paths.gratis_ia(), proveedor.id)
        except OSError as exc:
            logger.warning("IA: no se pudo olvidar el sondeo: %s", exc)
        self._ia_leer_marcas()
        self._ia_mostrar_condicionales()
        self._ia_refrescar_modelos()
        self._ia_actualizar_aviso()

    def _on_ia_modelo(self, event):
        self.txt_ia_otro.ChangeValue("")
        self._ia_actualizar_aviso()

    def _on_ia_otro(self, event):
        self._ia_actualizar_aviso()

    def _on_ia_gratis(self, event):
        # Sin anunciar: el lector ya lee la casilla.
        self._ia_refrescar_modelos()
        self._ia_actualizar_aviso()

    def _on_ia_restaurar(self, event):
        self.txt_ia_pregunta.SetValue(_(conversacion.PREGUNTA_INICIAL))
        anunciar(opciones_ia.TEXTO_INSTRUCCION_RESTAURADA)

    def _on_ia_probar_clave(self, event):
        self._prueba_clave.probar()

    def _ia_prueba_lista(self, bien, texto):
        self._prueba_clave.prueba_lista(bien, texto)

    def _ia_lista_recibida(self, muestra, marcas, proveedor):
        if not self._ventana:   # el diálogo pudo cerrarse mientras se descargaba
            return None
        self._ia_muestra = muestra
        if self._ia_proveedor_actual().id == proveedor.id:
            self._ia_marcas = marcas
        else:
            self._ia_leer_marcas()
        self._ia_mostrar_condicionales()
        self._ia_refrescar_modelos()
        self._ia_actualizar_aviso()
        return len(self._ia_filas())

    def _ia_ajustes_de_controles(self):
        actuales = ajustes_ia.leer(self._ruta)
        actuales.proveedor = self._ia_proveedor_actual().id
        actuales.direccion = self.txt_ia_direccion.GetValue().strip()
        actuales.modelo = opciones_ia.modelo_elegido(
            self._ia_id_en_lista(), self.txt_ia_otro.GetValue())
        actuales.tiempo_espera = int(self.sp_ia_tiempo.GetValue())
        return actuales

    def _cambios_ia(self):
        actuales = self._ia_ajustes_de_controles()
        actuales.pregunta = self.txt_ia_pregunta.GetValue()
        actuales.largo = self.cho_ia_largo.GetValue()
        actuales.solo_gratis = bool(self.chk_ia_gratis.GetValue())
        actuales.decir_analizando = bool(
            self.chk_ia_analizando.GetValue())
        return ajustes_ia.cambios(actuales)
