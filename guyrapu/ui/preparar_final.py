# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Último paso del Asistente de configuración inicial: el resumen de lo elegido."""

from __future__ import annotations

import wx

from guyrapu.capture import tiktok_sesion
from guyrapu.core import config as cfg
from guyrapu.core import diagnostico, resumen_asistente
from guyrapu.core.idioma import N_, _
from guyrapu.ui import formulario, tema, texto_a_medida, tema_de_sonido
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.preparar_paso import Paso
from guyrapu.ui.skin import desplazamiento
from guyrapu.youtube import credenciales

logger = diagnostico.obtener_logger(__name__)

ID = "final"
NOMBRE = N_("Resumen")
TITULO = resumen_asistente.TITULO_LISTO
FRASE = N_("Para empezar, pega el enlace de un directo en la ventana principal.")
IR_A = N_("Ir a {paso}")
IR_A_NOMBRE = N_("Ir a {paso}, {falta}")

AIRE_RESUMEN = 16
MAX_FILAS = 3
LETRAS_PIE = frozenset("abfos")


class _BotonFila(wx.Button):
    """Botón que no se deja enfocar mientras su fila está oculta."""

    def AcceptsFocusFromKeyboard(self):
        return self.IsShown() and super().AcceptsFocusFromKeyboard()


def _atributo(fuente, color):
    atributo = wx.TextAttr()
    atributo.SetFont(fuente)
    atributo.SetTextColour(color)
    return atributo


def _con_letra(texto, desde, ocupadas):
    """Pone la primera letra de acceso libre, desde `desde` y en derredor."""
    for indice in (list(range(desde, len(texto)))
                   + list(range(0, desde))):
        caracter = texto[indice]
        if (caracter.isascii() and caracter.isalpha()
                and caracter.lower() not in ocupadas):
            return (texto[:indice] + "&" + texto[indice:],
                    caracter.lower())
    return texto, None


class PasoFinal(Paso):
    id = ID
    nombre = NOMBRE
    titulo = TITULO
    frase = FRASE
    nombre_panel = "PasoFinal"

    def __init__(self, contexto):
        super().__init__(contexto)
        self.txt_resumen = None
        self._filas_sizer = None
        self._slots = []
        self._faltas = ()
        self._destinos = [None] * MAX_FILAS
        self._texto = ""
        self._recorte = None
        self._ajustando_alto = False
        contexto.al_cambiar_cuenta = self._al_cambiar_cuenta

    def _al_cambiar_cuenta(self):
        if self.panel is None or not self.panel.IsShown():
            return
        ir_a = getattr(self.contexto, "ir_a", None)
        if callable(ir_a):
            ir_a(ID)

    def _armar(self, vs):
        self._filas_sizer = wx.BoxSizer(wx.VERTICAL)
        for indice in range(MAX_FILAS):
            etiqueta = wx.StaticText(self.panel, label="", name="")
            boton = _BotonFila(self.panel, label="", name="")
            boton.Bind(
                wx.EVT_BUTTON,
                lambda evento, i=indice: self._ir_a_slot(i))
            fila = wx.BoxSizer(wx.HORIZONTAL)
            fila.Add(etiqueta, 1,
                     wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
                     formulario.ENTRE_BOTONES)
            fila.Add(boton, 0, wx.ALIGN_CENTER_VERTICAL)
            etiqueta.Hide()
            boton.Hide()
            self._slots.append((etiqueta, boton, fila))
        vs.Add(self._filas_sizer, 0, wx.EXPAND)
        self.txt_resumen = wx.TextCtrl(
            self.panel,
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2,
            name=_("Resumen"))
        nombre_accesible(self.txt_resumen, self.txt_resumen.GetName())
        self.txt_resumen.Bind(wx.EVT_SIZE, self._al_cambiar_texto)
        vs.Add(self.txt_resumen, 0, wx.EXPAND)
        self.panel.Bind(wx.EVT_SIZE, self._al_cambiar_tamano)
        self.refrescar()

    def _al_cambiar_tamano(self, evento):
        evento.Skip()
        self._ajustar_alto()

    def _al_cambiar_texto(self, evento):
        evento.Skip()
        if self._recorte is not None and not self._ajustando_alto:
            self._recortar_a_renglones(*self._recorte)

    def _ancho_panel(self):
        ancho = self.panel.GetClientSize().width
        if ancho <= 1:
            from guyrapu.ui import preparar_pasos
            ancho = self.panel.FromDIP(
                preparar_pasos.ANCHO_VENTANA - preparar_pasos.ANCHO_FRANJA
                - 2 * preparar_pasos.MARGEN)
        else:
            from guyrapu.ui import filas_ajuste_dibujo
            ancho -= filas_ajuste_dibujo.reserva_actual(self.panel)
        return max(1, ancho)

    def _partir_etiqueta(self, control, texto, ancho=None):
        if ancho is None:
            ancho = self._ancho_panel()
        dc = wx.ClientDC(control)
        dc.SetFont(control.GetFont())
        lineas = texto_a_medida.partir_en_renglones(
            texto, max(1, ancho), lambda t: dc.GetTextExtent(t).width)
        visible = "\n".join(lineas)
        if control.GetLabel() != visible:
            control.SetLabel(visible)
        if control.GetName() != texto:
            control.SetName(texto)

    def _puede_ir(self, paso_id):
        ir_a = getattr(self.contexto, "ir_a", None)
        if not callable(ir_a) or not paso_id:
            return False
        visibles = getattr(self.contexto, "visibles", None)
        return visibles is None or paso_id in visibles

    @staticmethod
    def _texto_sin_boton(texto, paso_id):
        if (paso_id == "voz" and texto == _(resumen_asistente.SIN_VOZ_FILA)):
            return _(resumen_asistente.SIN_VOZ_FALTA)
        if (paso_id == "cuentas"
                and texto == _(resumen_asistente.SIN_SESION_FILA)):
            return _(resumen_asistente.SIN_SESION_FALTA)
        return f"{texto}. {_(resumen_asistente.RESUELVE_PASOS)}"

    def _poner_boton_falta(self, boton, nombre, falta, ocupadas):
        base = _(IR_A).format(paso=nombre)
        desde = base.find(nombre)
        etiqueta, letra = _con_letra(base, max(0, desde), ocupadas)
        if letra:
            ocupadas.add(letra)
        boton.SetLabel(etiqueta)
        boton.SetToolTip(wx.Control.RemoveMnemonics(etiqueta))
        # Con un solo paso pendiente, su nombre ya lo dice «Ir a».
        falta = falta.removesuffix(f": {nombre}")
        falta = falta[0].lower() + falta[1:] if falta else ""
        nombre_accesible(boton, _(IR_A_NOMBRE).format(
            paso=nombre, falta=falta))

    def _reconstruir_filas(self, faltas):
        while self._filas_sizer.GetChildren():
            self._filas_sizer.Detach(0)
        self._faltas = tuple(faltas)
        self._destinos = [None] * MAX_FILAS
        ocupadas = set(LETRAS_PIE)
        for indice, (etiqueta, boton, fila) in enumerate(self._slots):
            if indice >= len(faltas):
                etiqueta.SetLabel("")
                etiqueta.SetName("")
                boton.SetLabel("")
                boton.SetName("")
                etiqueta.Hide()
                boton.Hide()
                continue
            texto, paso_id, nombre = faltas[indice]
            if self._puede_ir(paso_id):
                self._poner_boton_falta(boton, nombre, texto, ocupadas)
                ancho = (self._ancho_panel()
                         - boton.GetBestSize().width
                         - formulario.ENTRE_BOTONES)
                self._partir_etiqueta(etiqueta, texto, ancho)
                boton.Show(True)
                self._destinos[indice] = paso_id
            else:
                boton.SetLabel("")
                boton.SetName("")
                boton.Hide()
                self._partir_etiqueta(
                    etiqueta, self._texto_sin_boton(texto, paso_id))
            etiqueta.Show(True)
            hueco = (formulario.ENTRE_BOTONES
                     if self._filas_sizer.GetChildren() else 0)
            self._filas_sizer.Add(
                fila, 0, wx.EXPAND | (wx.TOP if hueco else 0), hueco)
        if faltas:
            self._filas_sizer.AddSpacer(formulario.CONTROL_A_ETIQUETA)

    def _ir_a_slot(self, indice):
        paso_id = self._destinos[indice]
        ir_a = getattr(self.contexto, "ir_a", None)
        if paso_id and callable(ir_a):
            ir_a(paso_id)

    def _renglones(self):
        ancho = 0
        try:
            ancho = desplazamiento.ancho_texto(self.txt_resumen)
        except Exception:
            ancho = 0
        if ancho <= 0:
            ancho = self.txt_resumen.GetClientSize().width
        if ancho <= 0:
            ancho = self._ancho_panel()
        dc = wx.ClientDC(self.txt_resumen)
        dc.SetFont(self.txt_resumen.GetFont())
        return texto_a_medida.renglones(
            self._texto, ancho, lambda t: dc.GetTextExtent(t).width)

    def _margen_resumen(self):
        for hijo, _dx, dy in getattr(
                self.txt_resumen.GetParent(), "_marcos", ()):
            if hijo is self.txt_resumen:
                return dy
        return 0

    def _recortar_a_renglones(self, alto, renglones):
        rect = desplazamiento._rect(self.txt_resumen)
        ancho = max(1, rect.right - rect.left)
        total = desplazamiento.alto_texto(self.txt_resumen, ancho)
        if total <= 0 or renglones <= 0:
            return
        renglon = max(1, total // renglones)
        visible = min(total, max(renglon, (alto // renglon) * renglon))
        if rect.bottom - rect.top == visible:
            return
        rect.bottom = rect.top + visible
        try:
            desplazamiento._poner_rect(self.txt_resumen, rect)
        except OSError:
            logger.debug("el cuadro de texto no admite recortar renglones")

    def _ajustar_alto(self):
        if self.txt_resumen is None or not self._texto:
            return
        if self._ajustando_alto:
            return
        alto_char = self.txt_resumen.GetCharHeight()
        if alto_char <= 0:
            return
        renglones = self._renglones()
        deseado = renglones * alto_char + AIRE_RESUMEN
        disponible = self.panel.GetClientSize().height
        if disponible > 0:
            margen = self._margen_resumen()
            arriba = self._filas_sizer.CalcMin().height
            disponible -= 2 * margen + arriba
            if disponible > 0:
                maximo = max(1, (disponible - AIRE_RESUMEN) // alto_char)
                deseado = min(renglones, maximo) * alto_char + AIRE_RESUMEN
        self._recorte = (deseado, renglones)
        minimo = self.txt_resumen.GetMinSize()
        if minimo.height == deseado:
            self._recortar_a_renglones(deseado, renglones)
            return
        self._ajustando_alto = True
        try:
            self.txt_resumen.SetMinSize((-1, deseado))
            self.panel.Layout()
            self._recortar_a_renglones(deseado, renglones)
        finally:
            self._ajustando_alto = False

    def _aplicar_estilos(self, lineas):
        texto = self.txt_resumen.GetValue()
        if not texto:
            return
        color = (wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOWTEXT)
                 if tema.ALTO_CONTRASTE else tema._T.text)
        fuente = self.txt_resumen.GetFont()
        self.txt_resumen.SetStyle(0, len(texto), _atributo(fuente, color))
        negrita = _atributo(fuente.Bold(), color)
        titulos = {_(resumen_asistente.GRUPO_TECLAS),
                   _(resumen_asistente.AL_TERMINAR),
                   _(resumen_asistente.ELEGIDO)}
        pos = 0
        for linea in lineas:
            if linea in titulos:
                self.txt_resumen.SetStyle(pos, pos + len(linea), negrita)
            pos += len(linea) + 1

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
            omitidos_ids=ids,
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
        self._reconstruir_filas(resumen.faltas)
        self._texto = "\n".join(resumen.lineas)
        self.txt_resumen.SetValue(self._texto)
        self._aplicar_estilos(resumen.lineas)
        self.txt_resumen.SetInsertionPoint(0)
        self._ajustar_alto()
