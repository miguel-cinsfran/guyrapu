# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Paso de las descripciones con IA del Asistente de configuración inicial."""

from __future__ import annotations

import wx

from guyrapu.ai import ajustes_ia
from guyrapu.ai import catalogo
from guyrapu.ai import opciones_ia
from guyrapu.ai import proveedores
from guyrapu.core import paths
from guyrapu.core.idioma import N_, _
from guyrapu.ui import formulario, preferencias_comun
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.ui.espera_sonora import EsperaSonora
from guyrapu.ui.preparar_paso import Paso
from guyrapu.ui.preferencias_comun import lista_con_nombre
from guyrapu.ui.preferencias_ia_clave import SeccionClaveIA
from guyrapu.ui.prueba_clave_ia import PruebaClaveIA

ID = "descripciones"
NOMBRE = N_("Descripciones con IA")
TITULO = N_("Elige quién describe las imágenes")
FRASE = N_(
    "Sirve para describir la escena, un vídeo o una imagen. Se puede dejar "
    "para después.")

_PROVEEDORES = tuple(
    proveedor for proveedor in proveedores.PROVEEDORES
    if not proveedor.pide_direccion)


class PasoDescripciones(Paso):
    id = ID
    nombre = NOMBRE
    titulo = TITULO
    frase = FRASE
    nombre_panel = "PasoDescripciones"
    a_medida = True

    def __init__(self, contexto):
        super().__init__(contexto)
        self.cho_proveedor = None
        self.cho_modelo = None
        self.ia_clave = None
        self.btn_probar_clave = None
        self.btn_obtener_clave = None
        self._prueba_clave = None
        self._espera = None
        self._muestra = None
        self._modelos_ids = []
        self._error_proveedor = False

    @classmethod
    def corresponde(cls, contexto) -> bool:
        return ajustes_ia.leer(paths.config_ini()).proveedor != "otro"

    def _proveedor_actual(self):
        indice = self.cho_proveedor.GetSelection()
        if 0 <= indice < len(_PROVEEDORES):
            return _PROVEEDORES[indice]
        return _PROVEEDORES[0]

    def _proveedor_guardado(self):
        guardado = proveedores.por_id(
            str(self.leer("ia", "proveedor") or ""))
        if guardado in _PROVEEDORES:
            return guardado
        return proveedores.por_id(proveedores.PREDETERMINADO)

    def _modelo_guardado(self) -> str:
        return str(self.leer("ia", "modelo") or "").strip()

    def _modelo_actual(self) -> str:
        indice = self.cho_modelo.GetSelection()
        if 0 <= indice < len(self._modelos_ids):
            return self._modelos_ids[indice]
        return ""

    def _filas_de(self, proveedor):
        filas = list(opciones_ia.filas_modelos(
            self._muestra_de_prueba(), proveedor, False))
        guardado = self._proveedor_guardado()
        modelo_guardado = self._modelo_guardado()
        if (proveedor.id == guardado.id and modelo_guardado
                and all(ident != modelo_guardado for ident, _et in filas)):
            filas.insert(0, (modelo_guardado, modelo_guardado))
        return filas

    def _elegir_modelo(self, proveedor, filas):
        guardado = self._proveedor_guardado()
        if proveedor.id == guardado.id:
            modelo = self._modelo_guardado()
            if modelo and any(ident == modelo for ident, _et in filas):
                return modelo
        sugerido = proveedor.modelo_sugerido
        if sugerido and any(ident == sugerido for ident, _et in filas):
            return sugerido
        return filas[0][0] if filas else ""

    def _llenar_modelos(self, proveedor):
        filas = self._filas_de(proveedor)
        self._modelos_ids = [ident for ident, _et in filas]
        if filas:
            textos = [etiqueta for _ident, etiqueta in filas]
        else:
            textos = [_(opciones_ia.TEXTO_SIN_MODELOS)]
        preferencias_comun.llenar_lista(self.cho_modelo, textos)
        elegido = self._elegir_modelo(proveedor, filas)
        if elegido in self._modelos_ids:
            self.cho_modelo.SetSelection(self._modelos_ids.index(elegido))
        else:
            self.cho_modelo.SetSelection(0)

    def _armar(self, vs):
        self._armar_campos(vs)
        self._armar_botones(vs)
        self._espera = EsperaSonora(self.panel)
        self._prueba_clave = PruebaClaveIA(
            self.panel, self.btn_probar_clave, _("Compro&bar clave"),
            self._espera, self.ia_clave, self._ajustes_de_prueba,
            self._muestra_de_prueba, anunciar=lambda texto: anunciar(texto))
        self.panel.Bind(wx.EVT_WINDOW_DESTROY, self._al_destruir)

    def _armar_campos(self, vs):
        guardado = self._proveedor_guardado()
        rotulo = wx.StaticText(self.panel, label=_("&Proveedor:"),
                               name=_("Proveedor"))
        self.cho_proveedor = lista_con_nombre(
            self.panel, _("&Proveedor:"),
            [_(proveedor.nombre) for proveedor in _PROVEEDORES])
        self.cho_proveedor.SetSelection(
            _PROVEEDORES.index(guardado))
        self.cho_proveedor.Bind(wx.EVT_CHOICE, self._al_cambiar_proveedor)
        formulario.agregar_fila(vs, rotulo, self.cho_proveedor)
        rotulo_modelo = wx.StaticText(self.panel, label=_("&Modelo:"),
                                      name=_("Modelo"))
        self.cho_modelo = lista_con_nombre(self.panel, _("&Modelo:"))
        self._llenar_modelos(self._proveedor_actual())
        formulario.agregar_fila(vs, rotulo_modelo, self.cho_modelo)
        self.ia_clave = SeccionClaveIA(
            self._proveedor_actual, self._al_cambiar_clave,
            permite_borrar=False)
        self.ia_clave.construir(self.panel, vs, agregar_botones=False)

    def _botones(self):
        return (self.ia_clave.btn_guardar, self.ia_clave.btn_nueva,
                self.btn_probar_clave, self.btn_obtener_clave)

    def _armar_botones(self, vs):
        self.btn_probar_clave = self.boton(
            _("Compro&bar clave"), self._al_probar_clave)
        self.btn_obtener_clave = self.ia_clave.crear_boton_obtener(self.panel)
        botones = preferencias_comun.fila_botones(
            self._botones(), borde=formulario.ENTRE_BOTONES)
        formulario.agregar_bloque(
            vs, botones, hueco=formulario.ENTRE_BOTONES)

    def _al_cambiar_proveedor(self, evento=None):
        self._llenar_modelos(self._proveedor_actual())
        self.ia_clave.actualizar()
        if self.panel is not None:
            self.panel.Layout()

    def _al_cambiar_clave(self):
        self._error_proveedor = not self._guardar_ia()

    def _guardar_ia(self):
        from guyrapu.ui import preparar_pasos

        return preparar_pasos.guardar_cambios(self.frame, (
            ("ia", "proveedor", self._proveedor_actual().id),
            ("ia", "modelo", self._modelo_actual()),
        ))

    def _ajustes_de_prueba(self):
        actuales = ajustes_ia.leer(paths.config_ini())
        actuales.proveedor = self._proveedor_actual().id
        actuales.modelo = self._modelo_actual()
        return actuales

    def _muestra_de_prueba(self):
        if self._muestra is None:
            self._muestra = catalogo.cargar(
                paths.catalogo_ia(), paths.catalogo_ia_empaquetado())
        return self._muestra

    def _al_probar_clave(self, evento=None):
        self._prueba_clave.probar()

    def _al_destruir(self, evento):
        if evento.GetEventObject() is self.panel:
            if self._prueba_clave is not None:
                self._prueba_clave.invalidar()
            if self._espera is not None:
                self._espera.detener()
        evento.Skip()

    def guardar(self) -> bool:
        if self.ia_clave.clave_escrita():
            self._error_proveedor = False
            if not self.ia_clave.guardar(anunciar_ok=False):
                return False
            return not self._error_proveedor
        if not self.ia_clave.hay_guardada():
            return True
        self._error_proveedor = False
        return self._guardar_ia()
