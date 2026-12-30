# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Último paso del Asistente de configuración inicial: el resumen de lo elegido."""

from __future__ import annotations

import wx

from guyrapu.capture import tiktok_sesion
from guyrapu.core import catalogo_ajustes
from guyrapu.core.idioma import N_, _
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.youtube import credenciales

ID = "final"
NOMBRE = N_("Resumen")
TITULO = N_("Todo listo")
FRASE = N_("Para empezar, pega el enlace de un directo en la ventana principal.")
SIN_VOZ = N_("sin voz")
CAMBIO = N_("Se cambia en Preferencias, Voces, Lectura y Guy.")
CAMBIO_IA = N_(
    "Se cambia en Preferencias, Voces, Lectura, Guy y Aplicaciones de IA.")
PERMISO_IA = N_("Permitir que una aplicación de IA use Guyrapu: {valor}")
SIN_CONFIGURAR = N_("Sin configurar: {pasos}.")


class PasoFinal:
    id = ID
    nombre = NOMBRE
    titulo = TITULO
    frase = FRASE

    @classmethod
    def corresponde(cls, contexto) -> bool:
        return True

    def __init__(self, contexto):
        self._contexto = contexto
        self.nombre = _(self.nombre)
        self.titulo = _(self.titulo)
        self.frase = _(self.frase)
        self.panel = None
        self.txt_resumen = None
        self._lineas = 0
        self._ajustando_alto = False

    @property
    def _frame(self):
        return self._contexto.frame

    def _leer(self, seccion: str, clave: str):
        from guyrapu.ui import gui_aplicar_preferencias

        entrada = catalogo_ajustes.ajuste(seccion, clave)
        return gui_aplicar_preferencias.leer_ajuste(self._frame, entrada)

    def construir(self, padre):
        self.panel = wx.Panel(padre, name="PasoFinal")
        vs = wx.BoxSizer(wx.VERTICAL)
        self.txt_resumen = wx.TextCtrl(
            self.panel, style=wx.TE_MULTILINE | wx.TE_READONLY,
            name=_("Resumen"))
        nombre_accesible(self.txt_resumen, self.txt_resumen.GetName())
        vs.Add(self.txt_resumen, 0, wx.EXPAND)
        self.panel.SetSizer(vs)
        self.panel.Bind(wx.EVT_SIZE, self._al_cambiar_tamano)
        self.refrescar()
        return self.panel

    def _si_no(self, valor) -> str:
        return _("Sí") if valor else _("No")

    def _al_cambiar_tamano(self, evento):
        evento.Skip()
        self._ajustar_alto()

    def _ajustar_alto(self):
        if self.txt_resumen is None or self._lineas <= 0:
            return
        if self._ajustando_alto:
            return
        alto_char = self.txt_resumen.GetCharHeight()
        if alto_char <= 0:
            return
        deseado = self._lineas * alto_char + 16
        disponible = self.panel.GetClientSize().height
        if disponible > 0:
            margen = 0
            for hijo, _dx, dy in getattr(self.txt_resumen.GetParent(),
                                         "_marcos", ()):
                if hijo is self.txt_resumen:
                    margen = dy
                    break
            disponible -= 2 * margen
            deseado = min(deseado, max(alto_char, disponible))
        minimo = self.txt_resumen.GetMinSize()
        if minimo.height == deseado:
            return
        self._ajustando_alto = True
        try:
            self.txt_resumen.SetMinSize((-1, deseado))
            self.panel.Layout()
        finally:
            self._ajustando_alto = False

    def _linea_sesion(self) -> str:
        hay_youtube = credenciales.hay_sesion()
        hay_tiktok = tiktok_sesion.hay_sesion()
        if hay_youtube and hay_tiktok:
            return _("Sesión iniciada: YouTube y TikTok.")
        if hay_youtube:
            return _("Sesión iniciada: YouTube.")
        if hay_tiktok:
            return _("Sesión iniciada: TikTok.")
        return _("Sin sesión iniciada en YouTube ni en TikTok.")

    def refrescar(self) -> None:
        from guyrapu.ui import preparar_ia

        if self.txt_resumen is None:
            return
        voz = str(self._leer("voz", "voz") or "") or _(SIN_VOZ)
        velocidad = self._leer("voz", "velocidad_voz")
        formato = str(self._leer("lectura", "formato_prefijo") or "")
        dice_nombre = formato in (
            "nombre_mensaje", "mensaje_nombre", "solo_nombre")
        con_ia = preparar_ia.PasoIA.corresponde(self._contexto)
        omitidos = tuple(getattr(self._contexto, "omitidos", ()))
        lineas = []
        if omitidos:
            lineas.append(_(SIN_CONFIGURAR).format(
                pasos=", ".join(omitidos)))
        lineas.extend([
            _("Voz: {voz}").format(voz=voz),
            _("Velocidad: {velocidad}").format(velocidad=velocidad),
            _("Anunciar nombre de quien escribe: {valor}").format(
                valor=self._si_no(dice_nombre)),
            _("Omitir emojis en la lista y al leer: {valor}").format(
                valor=self._si_no(bool(self._leer("texto", "limpiar_emojis")))),
            _("Omitir enlaces al leer: {valor}").format(
                valor=self._si_no(bool(self._leer("texto", "eliminar_urls")))),
            _("Guy suena por su cuenta de vez en cuando: {valor}").format(
                valor=self._si_no(str(self._leer("guy", "sonidos")) == "todo")),
        ])
        if con_ia:
            lineas.append(_(PERMISO_IA).format(
                valor=self._si_no(bool(self._leer("mcp", "activo")))))
        lineas.append(_("Transmitir desde este equipo: {valor}").format(
            valor=self._si_no(self._contexto.transmitir)))
        lineas.append(self._linea_sesion())
        lineas.append(_(CAMBIO_IA if con_ia else CAMBIO))
        self._lineas = len(lineas)
        self.txt_resumen.SetValue("\n".join(lineas))
        self._ajustar_alto()

    def primer_control(self):
        return self.txt_resumen

    def guardar(self) -> bool:
        return True
