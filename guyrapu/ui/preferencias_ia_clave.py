# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Sección de la clave de IA de la página Inteligencia artificial.

Dueña de su estado y de sus controles: la página solo la crea, le avisa
cuándo cambió el proveedor y le pide la clave para probar. La clave vive
en el Administrador de credenciales y nunca se muestra entera.
"""

from __future__ import annotations

import webbrowser

import wx

from guyrapu.ai import claves
from guyrapu.ai import opciones_ia
from guyrapu.core import diagnostico
from guyrapu.core.idioma import N_, _
from guyrapu.ui import confirmar, formulario, tema, texto_a_medida
from guyrapu.ui.preferencias_comun import nombre_de_etiqueta
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.ui.aviso_importante import avisar
from guyrapu.ui.tema import _T, _pintar, _tc
from guyrapu.voice import sound_player as _snd

logger = diagnostico.obtener_logger(__name__)

TEXTO_OBTENER_CLAVE = N_("Obtene&r clave")
TEXTO_CAMBIAR_CLAVE = N_("Cambiar clav&e")


class SeccionClaveIA:
    """Clave del proveedor elegido: guardada, nueva o por escribir."""

    def __init__(self, proveedor_actual, al_cambiar_clave,
                 permite_borrar=True):
        self._proveedor_actual = proveedor_actual
        self._al_cambiar_clave = al_cambiar_clave
        self._permite_borrar = permite_borrar
        self._panel = None
        self._escribiendo = False
        self.btn_probar = None
        self.btn_obtener = None

    def construir(self, panel, sizer, agregar_botones=True):
        self._panel = panel
        # Traductores: rótulo de la clave de IA del proveedor elegido.
        etiqueta = wx.StaticText(panel, label=_("Cla&ve:"))
        _pintar(etiqueta, fg=_T.text)
        self.txt_estado = wx.TextCtrl(
            panel, style=wx.TE_MULTILINE | wx.TE_READONLY,
            name="EstadoClaveIA")
        self.txt_clave = wx.TextCtrl(
            panel, style=wx.TE_PASSWORD, name="ClaveIA")
        campo = wx.BoxSizer(wx.VERTICAL)
        campo.Add(self.txt_estado, 0, wx.EXPAND)
        campo.Add(self.txt_clave, 0, wx.EXPAND)
        formulario.agregar_fila(sizer, etiqueta, campo)
        self._crear_botones(panel, sizer, agregar_botones)
        texto_a_medida.a_medida(self.txt_estado, 1, 2)
        if not getattr(self, "_mostrar_enlazado", False):
            self._mostrar_enlazado = True
            panel.Bind(wx.EVT_SHOW, self._al_mostrar_panel)
        self.actualizar()
        _tc(self.txt_estado)
        _tc(self.txt_clave)

    def _al_mostrar_panel(self, evento):
        evento.Skip()
        if evento.IsShown():
            texto_a_medida.a_medida(self.txt_estado, 1, 2)

    def _crear_botones(self, panel, sizer, agregar_botones=True):
        self.btn_guardar = wx.Button(
            panel, label=_("G&uardar clave"), name="GuardarClaveIA")
        self.btn_guardar.Bind(wx.EVT_BUTTON, self._on_guardar)
        etiqueta = _(TEXTO_CAMBIAR_CLAVE)
        self.btn_nueva = wx.Button(
            panel, label=etiqueta,
            name=nombre_de_etiqueta(etiqueta))
        self.btn_nueva.Bind(wx.EVT_BUTTON, self._on_nueva)
        botones = [self.btn_guardar, self.btn_nueva]
        if agregar_botones:
            self.btn_probar = wx.Button(
                panel, label=_("Compro&bar clave"),
                name=_("Comprobar clave"))
            botones.append(self.btn_probar)
            botones.append(self.crear_boton_obtener(panel))
        self.btn_borrar = None
        if self._permite_borrar:
            self.btn_borrar = wx.Button(
                panel, label=_("E&liminar clave guardada"),
                name="BorrarClaveIA")
            self.btn_borrar.Bind(wx.EVT_BUTTON, self._on_borrar)
            tema.boton_peligro(self.btn_borrar)
            if agregar_botones:
                botones.append(self.btn_borrar)
        if agregar_botones:
            self._agregar_fila_botones(sizer, botones)

    def _agregar_fila_botones(self, sizer, botones):
        fila = wx.BoxSizer(wx.HORIZONTAL)
        fila.AddStretchSpacer(1)
        for boton in botones:
            # Con el hueco a la izquierda, el último a la vista termina justo
            # donde termina el campo, sea cual sea.
            fila.Add(boton, 0, wx.LEFT | wx.BOTTOM, formulario.ENTRE_BOTONES)
        fila._sin_sangria = True
        formulario.agregar_fila(sizer, None, fila, dentro=True)

    def actualizar(self):
        """Vuelve al estado que corresponde al proveedor elegido."""
        self._escribiendo = False
        self.txt_clave.SetValue("")
        self._mostrar()

    def clave_para_probar(self):
        """La escrita si se está escribiendo, si no la guardada, si no ""."""
        return self.clave_escrita() or self._guardada()

    def clave_escrita(self):
        """La escrita sin bordes si se está escribiendo, si no ""."""
        if self.txt_clave.IsShown():
            return self.txt_clave.GetValue().strip()
        return ""

    def hay_guardada(self):
        """Si el proveedor elegido ya tiene una clave guardada."""
        return bool(self._guardada())

    def revisar_para_probar(self, clave):
        """Valida la escrita y anuncia el problema, si lo hay.

        La guardada ya está guardada: no se valida. Devuelve True cuando
        se puede probar.
        """
        escrita = self.clave_escrita()
        if escrita:
            problema = opciones_ia.problema_de_clave(
                self._proveedor_actual(), escrita)
            if problema:
                if opciones_ia.se_puede_usar_igual(escrita):
                    if not self._advertir_formato(problema):
                        self.txt_clave.SetFocus()
                        return False
                else:
                    _snd.reproducir("ia_error")
                    anunciar(problema)
                    return False
        if not clave:
            anunciar(opciones_ia.TEXTO_FALTA_CLAVE)
            return False
        return True

    def _advertir_formato(self, problema):
        """Abre el aviso de formato ajeno y dice si se usa la clave igual."""
        proveedor = self._proveedor_actual()
        _snd.reproducir("ia_error")
        mensaje = problema + "\n" + _(opciones_ia.TEXTO_CLAVE_USAR_IGUAL)
        return confirmar.preguntar(
            self._panel, mensaje,
            _(opciones_ia.TEXTO_TITULO_CLAVE).format(
                proveedor=proveedor.nombre),
            _(opciones_ia.TEXTO_BOTON_USAR_IGUAL),
            _(opciones_ia.TEXTO_BOTON_CORREGIR),
            icono=confirmar.ICON_WARNING, predeterminado_si=False)

    def _guardada(self):
        try:
            return claves.leer(self._proveedor_actual().id) or ""
        except Exception as exc:
            logger.warning("IA: sin clave guardada: %s", exc)
            return ""

    def _mostrar(self):
        guardada = self._guardada()
        hay = bool(guardada)
        escribiendo = hay and self._escribiendo
        self.txt_estado.SetValue(opciones_ia.estado_de_clave(guardada))
        if hay and not escribiendo:
            self.txt_estado.Show(True)
            self.txt_clave.Show(False)
        else:
            self.txt_clave.Show(True)
            self.txt_estado.Show(False)
        self.btn_guardar.Show(not hay or escribiendo)
        self.btn_nueva.Show(hay and not escribiendo)
        if self.btn_borrar is not None:
            self.btn_borrar.Show(hay)
        self._actualizar_obtener()
        if self._panel is not None:
            self._panel.Layout()

    def crear_boton_obtener(self, panel):
        """Crea el botón que abre la página del proveedor para obtener la clave."""
        if self.btn_obtener is not None:
            return self.btn_obtener
        etiqueta = _(TEXTO_OBTENER_CLAVE)
        self.btn_obtener = wx.Button(
            panel, label=etiqueta,
            name=nombre_de_etiqueta(etiqueta))
        self.btn_obtener.Bind(wx.EVT_BUTTON, self._on_obtener)
        self._actualizar_obtener()
        return self.btn_obtener

    def _url_clave(self):
        return getattr(self._proveedor_actual(), "url_clave", None) or ""

    def _actualizar_obtener(self):
        if self.btn_obtener is None:
            return
        self.btn_obtener.Show(bool(self._url_clave()))
        if self._panel is not None:
            self._panel.Layout()

    def _on_obtener(self, event=None):
        url = self._url_clave()
        if not url:
            return
        anunciar(_(opciones_ia.TEXTO_ABRE_NAVEGADOR))
        webbrowser.open(url)

    def _on_nueva(self, event):
        self._escribiendo = True
        self._mostrar()
        self.txt_clave.SetFocus()

    def _revisar_guardado(self, clave):
        """Dice si la clave se puede guardar, después de avisar si no."""
        problema = opciones_ia.problema_de_clave(
            self._proveedor_actual(), clave)
        if not problema:
            return True
        if opciones_ia.se_puede_usar_igual(clave):
            return self._advertir_formato(problema)
        avisar(problema, "ia_error", error=True)
        return False

    def guardar(self, anunciar_ok=True):
        """Valida y guarda la clave escrita; dice si quedó guardada."""
        clave = self.txt_clave.GetValue().strip()
        if not self._revisar_guardado(clave):
            self.txt_clave.SetFocus()
            return False
        proveedor = self._proveedor_actual()
        try:
            claves.guardar(proveedor.id, clave)
        except Exception as exc:
            logger.warning("IA: no se pudo guardar la clave: %s", exc)
            avisar(opciones_ia.TEXTO_CLAVE_NO_GUARDADA, "ia_error",
                   error=True)
            return False
        self.txt_clave.SetValue("")
        self._escribiendo = False
        self._mostrar()
        if anunciar_ok:
            self.txt_estado.SetFocus()
            anunciar(opciones_ia.TEXTO_CLAVE_GUARDADA)
        self._al_cambiar_clave()
        return True

    def _on_guardar(self, event):
        self.guardar()

    def _on_borrar(self, event):
        proveedor = self._proveedor_actual()
        mensaje = opciones_ia.TEXTO_CONFIRMAR_BORRADO.format(
            proveedor=proveedor.nombre)
        if not confirmar.preguntar(
                self._panel, mensaje, _("Eliminar clave"),
                _("&Eliminar clave"), _("&Cancelar"),
                icono=confirmar.ICON_WARNING, predeterminado_si=False,
                peligro=True):
            self.btn_borrar.SetFocus()
            return
        try:
            claves.borrar(proveedor.id)
        except Exception as exc:
            logger.warning("IA: no se pudo borrar la clave: %s", exc)
            avisar(opciones_ia.TEXTO_CLAVE_NO_BORRADA, "ia_error",
                   error=True)
            return
        self.txt_clave.SetValue("")
        self._escribiendo = False
        self._mostrar()
        self.txt_clave.SetFocus()
        anunciar(opciones_ia.TEXTO_CLAVE_BORRADA)
        self._al_cambiar_clave()
