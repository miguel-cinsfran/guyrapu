# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Último paso del Asistente de configuración inicial: el resumen de lo elegido."""

from __future__ import annotations

import wx

from guyrapu.capture import tiktok_sesion
from guyrapu.core import config as cfg
from guyrapu.core.idioma import N_, _
from guyrapu.ui import formulario, tema_de_sonido
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.preparar_paso import Paso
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
AL_TERMINAR_INSTALA = N_("Al terminar: se instala OBS.")
AL_TERMINAR_PERFILES = N_("Al terminar: se preparan los perfiles.")
AL_TERMINAR_AMBOS = N_(
    "Al terminar: se instala OBS y se preparan los perfiles.")
AL_TERMINAR_NADA = N_("Al terminar: no se prepara ningún perfil.")
AL_TERMINAR_EQUIPO = N_("Al terminar se agrega a OBS: {equipo}.")
MICROFONO = N_("micrófono")
CAMARA = N_("cámara")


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

    def _linea_diseno_chat(self) -> str:
        from guyrapu.core import rutas_escena
        from guyrapu.obs import disenos_chat, disenos_chat_propios

        propios = disenos_chat_propios.cargar(
            rutas_escena.disenos_chat_propios())
        diseno = disenos_chat.por_clave(
            self.leer("overlay", "diseno_chat"), propios)
        return _("Diseño del chat en el vídeo: {diseno}.").format(
            diseno=_(diseno.nombre))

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

    def _linea_equipo(self, omitidos) -> str:
        from guyrapu.ui import preparar_equipo

        if _(preparar_equipo.NOMBRE) in omitidos:
            return ""
        eleccion = getattr(self.contexto, "eleccion", None)
        if eleccion is None or len(eleccion) < 3:
            return ""
        partes = []
        if eleccion[2]:
            partes.append(_(MICROFONO))
        if len(eleccion) > 3 and eleccion[3]:
            partes.append(_(CAMARA))
        if not partes:
            return ""
        return _(AL_TERMINAR_EQUIPO).format(equipo=_(" y ").join(partes))

    def _linea_obs(self, omitidos) -> str:
        from guyrapu.ui import preparar_obs

        lineas = []
        if _(preparar_obs.NOMBRE) not in omitidos:
            eleccion = getattr(self.contexto, "eleccion", None)
            prepara = eleccion is None or bool(eleccion[0])
            instala = not bool(getattr(self.contexto, "obs_instalado", False))
            if instala and prepara:
                lineas.append(_(AL_TERMINAR_AMBOS))
            elif instala:
                lineas.append(_(AL_TERMINAR_INSTALA))
            elif prepara:
                lineas.append(_(AL_TERMINAR_PERFILES))
            else:
                lineas.append(_(AL_TERMINAR_NADA))
        linea = self._linea_equipo(omitidos)
        if linea:
            lineas.append(linea)
        return "\n".join(lineas)

    def refrescar(self) -> None:
        from guyrapu.ui import preparar_ia

        if self.txt_resumen is None:
            return
        voz = str(self.leer("voz", "voz") or "") or _(SIN_VOZ)
        velocidad = self.leer("voz", "velocidad_voz")
        formato = str(self.leer("lectura", "formato_prefijo") or "")
        dice_nombre = formato in (
            "nombre_mensaje", "mensaje_nombre", "solo_nombre")
        con_ia = preparar_ia.PasoIA.corresponde(self.contexto)
        omitidos = tuple(getattr(self.contexto, "omitidos", ()))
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
                valor=self._si_no(bool(self.leer(
                    "texto", "limpiar_emojis")))),
            _("Omitir enlaces al leer: {valor}").format(
                valor=self._si_no(bool(self.leer(
                    "texto", "eliminar_urls")))),
            _("Tema de sonido: {tema}").format(
                tema=tema_de_sonido.nombre_visible_tema(
                    cfg.tema_sonido_actual())),
            _("Guy suena por su cuenta de vez en cuando: {valor}").format(
                valor=self._si_no(str(self.leer(
                    "guy", "sonidos")) == "todo")),
        ])
        if con_ia:
            lineas.append(_(PERMISO_IA).format(
                valor=self._si_no(bool(self.leer("mcp", "activo")))))
        lineas.append(_("Transmitir desde este equipo: {valor}").format(
            valor=self._si_no(self.contexto.transmitir)))
        if self.contexto.transmitir:
            lineas.append(self._linea_diseno_chat())
            linea_obs = self._linea_obs(omitidos)
            if linea_obs:
                lineas.append(linea_obs)
        lineas.append(self._linea_sesion())
        lineas.append(_(CAMBIO_IA if con_ia else CAMBIO))
        self._lineas = len(lineas)
        self.txt_resumen.SetValue("\n".join(lineas))
        self._ajustar_alto()
