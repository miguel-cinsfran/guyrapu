# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Último paso del Asistente de configuración inicial: el resumen de lo elegido."""

from __future__ import annotations

import wx

from guyrapu.capture import tiktok_sesion
from guyrapu.core import config as cfg
from guyrapu.core import resumen_asistente
from guyrapu.core.idioma import N_, _
from guyrapu.ui import formulario, tema_de_sonido
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.preparar_paso import Paso
from guyrapu.youtube import credenciales

ID = "final"
NOMBRE = N_("Resumen")
TITULO = resumen_asistente.TITULO_LISTO
FRASE = N_("Para empezar, pega el enlace de un directo en la ventana principal.")


class PasoFinal(Paso):
    id = ID
    nombre = NOMBRE
    titulo = TITULO
    frase = FRASE
    nombre_panel = "PasoFinal"

    def __init__(self, contexto):
        super().__init__(contexto)
        self.txt_resumen = None
        self._lineas = 0
        self._ajustando_alto = False

    def _armar(self, vs):
        self.txt_resumen = wx.TextCtrl(
            self.panel, style=wx.TE_MULTILINE | wx.TE_READONLY,
            name=_("Resumen"))
        nombre_accesible(self.txt_resumen, self.txt_resumen.GetName())
        formulario.agregar_bloque(vs, self.txt_resumen)
        self.panel.Bind(wx.EVT_SIZE, self._al_cambiar_tamano)
        self.refrescar()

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

    def _nombre_diseno_chat(self) -> str:
        from guyrapu.core import rutas_escena
        from guyrapu.obs import disenos_chat, disenos_chat_propios

        propios = disenos_chat_propios.cargar(
            rutas_escena.disenos_chat_propios())
        diseno = disenos_chat.por_clave(
            self.leer("overlay", "diseno_chat"), propios)
        return _(diseno.nombre)

    def _teclas(self) -> dict[str, str]:
        leer = getattr(self.frame, "_accel", None)
        if not callable(leer):
            return {}
        teclas = {}
        for accion in ("pausa", "silenciar_lectura", "anunciar_estado"):
            tecla = str(leer(accion) or "").lstrip("\t")
            if tecla:
                teclas[accion] = tecla
        return teclas

    def _datos(self):
        from guyrapu.ui import preparar_equipo, preparar_ia, preparar_obs

        contexto = self.contexto
        formato = str(self.leer("lectura", "formato_prefijo") or "")
        omitidos = tuple(getattr(contexto, "omitidos", ()) or ())
        ids = tuple(getattr(contexto, "omitidos_ids", ()) or ())
        ajustes = getattr(contexto, "eleccion", None)
        transmitir = bool(contexto.transmitir)
        return resumen_asistente.Datos(
            omitidos=omitidos,
            voz=str(self.leer("voz", "voz") or ""),
            velocidad=self.leer("voz", "velocidad_voz"),
            dice_nombre=formato in (
                "nombre_mensaje", "mensaje_nombre", "solo_nombre"),
            limpiar_emojis=bool(self.leer("texto", "limpiar_emojis")),
            eliminar_urls=bool(self.leer("texto", "eliminar_urls")),
            tema=tema_de_sonido.nombre_visible_tema(
                cfg.tema_sonido_actual()),
            guy_todo=str(self.leer("guy", "sonidos") or "") == "todo",
            con_ia=preparar_ia.PasoIA.corresponde(contexto),
            mcp_activo=bool(self.leer("mcp", "activo")),
            transmitir=transmitir,
            diseno_chat=self._nombre_diseno_chat() if transmitir else "",
            obs_omitido=(preparar_obs.ID in ids
                         or _(preparar_obs.NOMBRE) in omitidos),
            equipo_omitido=(preparar_equipo.ID in ids
                            or _(preparar_equipo.NOMBRE) in omitidos),
            obs_instalado=bool(getattr(contexto, "obs_instalado", False)),
            prepara_perfiles=(ajustes is None or bool(ajustes[0])),
            microfono=bool(ajustes is not None and len(ajustes) > 2
                           and ajustes[2]),
            camara=bool(ajustes is not None and len(ajustes) > 3
                        and ajustes[3]),
            hay_youtube=credenciales.hay_sesion(),
            hay_tiktok=tiktok_sesion.hay_sesion(),
            teclas=self._teclas(),
        )

    def refrescar(self) -> None:
        if self.txt_resumen is None:
            return
        resumen = resumen_asistente.armar(self._datos())
        self.titulo = resumen.titulo
        self.nombre = resumen.titulo
        self._lineas = len(resumen.lineas)
        self.txt_resumen.SetValue("\n".join(resumen.lineas))
        self.txt_resumen.SetInsertionPoint(0)
        self._ajustar_alto()
