# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Oferta de la voz natural recomendada en el paso Voz del asistente.

Tiene el texto, el botón, la pregunta, la espera y qué hacer al terminar.
`preparar_voz` solo la coloca y recibe el motor y la voz nuevos.
"""

from __future__ import annotations

import threading

import wx

from guyrapu.core import (config, diagnostico, paquetes_catalogo,
                          paquetes_instalacion, red, voces_disponibles,
                          voces_naturales_fichas, voz_recomendada)
from guyrapu.core.idioma import N_, _, idioma_actual
from guyrapu.ui import confirmar, formulario, temporizador, voces_instalacion
from guyrapu.ui.accesibilidad import nombre_accesible
from guyrapu.ui.preferencias_comun import nombre_de_etiqueta
from guyrapu.ui.ventana_espera import VentanaEspera
from guyrapu.voice import motores, proveedores, sound_player as _snd

logger = diagnostico.obtener_logger(__name__)

_OFERTA = N_(
    "Una voz natural se entiende mejor que las que trae Windows. La "
    "recomendada para este equipo es {voz}.")
_NATURAL = N_("{nombre}, natural de Windows")
_INSTALAR = N_("&Instalar voz natural")
_USAR = N_("&Usar voz natural")
_PREGUNTA = N_("Se va a descargar {voz}. Son {tamano}.")
_TITULO = N_("Instalar voz natural")
_TEXTO_LEER = N_("Leyendo la lista de paquetes de voces.")
_ERROR_LISTA = N_(
    "No se pudo cargar la lista de paquetes de voces: {motivo}. Comprueba la "
    "conexión a internet y vuelve a intentarlo.")
_SIN_PAQUETE = N_(
    "No se encontró la voz recomendada en la lista de paquetes de voces.")


class _PanelOferta(wx.Panel):
    """Los controles de la oferta no son controles directos del paso."""

    def AcceptsFocusFromKeyboard(self):
        return False


def _cerrar_espera(espera, cerrada, codigo):
    if cerrada:
        return
    cerrada.append(True)
    try:
        espera.EndModal(codigo)
    except RuntimeError as error:
        logger.debug("la espera ya no existe: %s", error)


def _pedir_catalogo():
    texto = red.pedir_texto(paquetes_catalogo.URL_CATALOGO)
    paquetes, descartes = paquetes_catalogo.leer(
        texto, config.APP_VERSION, {"voz"},
        tuple(proveedor.id for proveedor in proveedores.PROVEEDORES))
    for motivo in descartes:
        logger.info("paquete de voces descartado: %s", motivo)
    return paquetes


def _primera_voz(paquete) -> str:
    if not isinstance(paquete, dict):
        return ""
    voces = paquete.get("voces")
    if not isinstance(voces, list):
        return ""
    for voz in voces:
        if not isinstance(voz, dict):
            continue
        nombre = voz.get("nombre")
        if isinstance(nombre, str) and nombre.strip():
            return nombre
    return ""


class Oferta:
    """El texto y el botón de la voz natural recomendada para el paso."""

    def __init__(self, padre, motor_actual, al_aplicar):
        self._padre = padre
        self._ventana = wx.GetTopLevelParent(padre) or padre
        self._al_aplicar = al_aplicar
        self._espera = None
        self._ultimo_porcentaje = None
        self._sonido = None
        self._recomendada = None
        self._texto = ""
        self.panel = None
        self.boton = None
        self._preparar(motor_actual)

    @staticmethod
    def _instalados():
        return (paquetes_instalacion.instalados("voz")
                + voces_naturales_fichas.instaladas())

    def _preparar(self, motor_actual):
        motivo = motores.motivo_no_disponible(voz_recomendada.PHONON)
        recomendada = voz_recomendada.recomendar(
            idioma_actual(), self._instalados(), motivo)
        if recomendada is None:
            return
        if recomendada.instalada and recomendada.motor == motor_actual:
            return
        self._recomendada = recomendada
        self._texto = _(_OFERTA).format(voz=self._nombre_voz(recomendada))

    @staticmethod
    def _nombre_voz(recomendada) -> str:
        if recomendada.motor == voz_recomendada.PHONON:
            proveedor = proveedores.obtener(recomendada.motor)
            base = (proveedor.nombre_corto if proveedor is not None
                    else recomendada.motor)
            return f"{base} {voces_disponibles.nombre_idioma(idioma_actual())}"
        paquete = recomendada.paquete or {}
        return _(_NATURAL).format(nombre=paquete.get("nombre", ""))

    def _etiqueta(self) -> str:
        plantilla = (_USAR if self._recomendada.instalada else _INSTALAR)
        return _(plantilla)

    def _nombre_boton(self, etiqueta) -> str:
        base = nombre_de_etiqueta(etiqueta)
        estado = (self._texto[:-1] if self._texto.endswith(".")
                  else self._texto)
        if estado and not estado.startswith("Guyrapu"):
            estado = estado[:1].lower() + estado[1:]
        return f"{base}, {estado}"

    def colocar(self, sizer):
        """Crea y agrega la oferta al sizer del paso, si corresponde."""
        if self._recomendada is None:
            return None
        etiqueta = self._etiqueta()
        self.panel = _PanelOferta(
            self._padre, style=0, name="OfertaVozNatural")
        texto = wx.StaticText(self.panel, label=self._texto, name=self._texto)
        texto.Wrap(self._padre.FromDIP(formulario.ANCHO_MINIMO))
        self.boton = wx.Button(
            self.panel, label=etiqueta,
            name=nombre_de_etiqueta(etiqueta))
        nombre_accesible(self.boton, self._nombre_boton(etiqueta))
        self.boton.Bind(wx.EVT_BUTTON, self._al_pulsar)
        interior = wx.BoxSizer(wx.VERTICAL)
        interior.Add(texto, 0, wx.EXPAND)
        interior.Add(self.boton, 0, wx.TOP, formulario.ENTRE_BOTONES)
        self.panel.SetSizer(interior)
        formulario.agregar_bloque(sizer, self.panel)
        return self.panel

    def ocultar(self):
        if self.panel is None:
            return
        padre = self.panel.GetParent()
        self.panel.Hide()
        if padre is not None and padre:
            padre.Layout()

    def _al_pulsar(self, evento=None):
        if self._recomendada is None or self.boton is None:
            return
        if self._recomendada.instalada:
            self._usar()
        elif self._recomendada.motor == voz_recomendada.PHONON:
            self._instalar_phonon()
        else:
            self._instalar_natural()

    def _usar(self):
        voz = _primera_voz(self._recomendada.paquete)
        _snd.reproducir("listo")
        self._aplicar(voz)

    def _aplicar(self, voz):
        motor = self._recomendada.motor
        self.ocultar()
        self._al_aplicar(motor, voz)

    def _instalar_natural(self):
        ficha = self._recomendada.paquete
        entrada = voces_disponibles.PaqueteVoz(ficha, None)
        self._sonido = None
        voces_instalacion.instalar(
            [entrada], "instalar", self._crear_espera, self._poner_espera,
            self._aviso_porcentaje, self._preparar_paquete, self._terminar,
            padre=self._ventana, con_uso=False)
        if self._sonido == "listo":
            self._aplicar(_primera_voz(ficha))
        else:
            self._enfocar_boton()

    def _confirmar(self, entrada) -> bool:
        nombre = voces_disponibles.nombre(entrada)
        mensaje = _(_PREGUNTA).format(
            voz=nombre, tamano=voces_disponibles.tamano(entrada))
        aviso = voces_disponibles.aviso_uso(entrada)
        if aviso:
            mensaje = f"{mensaje} {aviso[:1].upper()}{aviso[1:]}."
        return confirmar.preguntar(
            self._ventana, mensaje,
            voces_instalacion.titulo("instalar", 1, nombre),
            _("&Instalar"), _("&Cancelar"), predeterminado_si=True)

    def _instalar_phonon(self):
        paquetes = self._leer_catalogo()
        if paquetes is None:
            self._enfocar_boton()
            return
        paquete = voz_recomendada.buscar(
            paquetes, voz_recomendada.PHONON, idioma_actual())
        if paquete is None:
            self._avisar_error(_(_SIN_PAQUETE))
            self._enfocar_boton()
            return
        entrada = voces_disponibles.PaqueteVoz(paquete, None)
        if not self._confirmar(entrada):
            self._enfocar_boton()
            return
        self._sonido = None
        voces_instalacion.instalar(
            [entrada], "instalar", self._crear_espera, self._poner_espera,
            self._aviso_porcentaje, self._preparar_paquete, self._terminar,
            padre=self._ventana)
        if self._sonido == "listo":
            self._aplicar(_primera_voz(paquete))
        else:
            self._enfocar_boton()

    def _leer_catalogo(self):
        parada = threading.Event()
        espera = VentanaEspera(
            self._ventana, _(_TITULO), _(_TEXTO_LEER), parada=parada)
        resultado = {}
        cerrada = []

        def cerrar_modal(codigo):
            _cerrar_espera(espera, cerrada, codigo)

        def revisar():
            if parada.is_set():
                cerrar_modal(wx.ID_CANCEL)

        def cerrar_lista(paquetes):
            if parada.is_set():
                return
            resultado["paquetes"] = paquetes
            cerrar_modal(wx.ID_OK)

        def fallo(error):
            if parada.is_set():
                return
            resultado["error"] = error
            try:
                espera.terminar(
                    _(_ERROR_LISTA).format(motivo=error), error=True)
            except RuntimeError as exc:
                logger.debug("la espera ya no existe: %s", exc)

        def trabajo():
            try:
                paquetes = _pedir_catalogo()
            except Exception as error:
                wx.CallAfter(fallo, error)
                return
            wx.CallAfter(cerrar_lista, paquetes)

        reloj = temporizador.repetido(espera, revisar)
        reloj.Start(100)
        try:
            espera.correr(trabajo, "CatalogoVozNatural")
        finally:
            reloj.Stop()
        return resultado.get("paquetes")

    def _avisar_error(self, texto):
        _snd.reproducir("error")
        confirmar.avisar(
            self._ventana, texto, _(_TITULO), _("&Aceptar"),
            icono=confirmar.ICON_ERROR)

    def _enfocar_boton(self):
        if self.panel is None or self.boton is None:
            return
        try:
            if self.panel.IsShown() and self.boton.IsShown():
                self.boton.SetFocus()
        except RuntimeError:
            pass

    def _crear_espera(self, titulo, texto, parada):
        return VentanaEspera(self._ventana, titulo, texto, parada=parada)

    def _poner_espera(self, espera):
        self._espera = espera

    def _preparar_paquete(self):
        self._ultimo_porcentaje = None

    def _aviso_porcentaje(self, porcentaje, nombre):
        self._ultimo_porcentaje = voces_instalacion.aviso_porcentaje(
            self._espera, self._ultimo_porcentaje, porcentaje, nombre)

    def _terminar(self, texto, sonido):
        self._sonido = sonido
        voces_instalacion.terminar_instalacion(
            self._espera, texto, sonido)
