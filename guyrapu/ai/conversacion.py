# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Conversación de IA con visión, sin protocolo ni red.

La conversación es neutral: guarda Mensajes y elige el protocolo recién
al armar el pedido, así cambiar de modelo a mitad no rompe el turno.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from guyrapu.ai import protocolos
from guyrapu.core.idioma import N_, _

PREGUNTA_INICIAL = N_("Revisa esta captura de la transmisión como si fueras "
                      "el público. Primero di si hay algún problema: algo en "
                      "negro, cortado, tapado por otra cosa, fuera de cuadro, "
                      "borroso o con texto que no se lee. Si no hay ninguno, "
                      "empieza diciendo que todo se ve bien. Después describe "
                      "en pocas frases qué se ve y dónde está cada cosa, con "
                      "posiciones simples como arriba a la izquierda o en el "
                      "centro, y menciona brevemente los colores y los "
                      "adornos.")

CORTA = "corta"
MEDIA = "media"
LARGA = "larga"
TIPO_CAPTURA = "captura"
TIPO_PREGUNTA = "pregunta"
TIPO_RESPUESTA = "respuesta"

# Traductores: lo que Guyrapu muestra en el vídeo; {texto} es el de la pieza.
MOSTRANDO = N_("Guyrapu está mostrando en el vídeo: {texto}.")
# Traductores: pedido a la IA cuando Guyrapu muestra una pieza en el vídeo.
PEDIDO_VIDEO = N_("Dime si esa pieza se lee bien, dónde está y si tapa algo "
                  "importante. Fíjate en una cara o en texto de otra fuente.")

_BASE_POR_LARGO = {CORTA: 400, MEDIA: 900, LARGA: 2000}
_EXTRA_RAZONAMIENTO = 4000


class SinCaptura(Exception):
    pass


class SinTexto(Exception):
    pass


def prompt_sistema(descripcion_escena):
    """El prompt fijo, con la descripción de OBS si la hay."""
    base = _("Eres el asistente de un streamer. Responde siempre en español, "
             "en prosa breve, sin markdown, sin listas, sin títulos y sin "
             "emojis: la respuesta se lee con un lector de pantalla. Ve "
             "directo a lo que se pregunta. Cada palabra tiene que aportar algo "
             "que se vea: nada de relleno. Si en la imagen hay texto que se "
             "pueda leer, cítalo tal como está escrito: si no hay, no lo "
             "menciones. Si algo no se distingue en la imagen, dilo en vez "
             "de suponer. Cuando recibas la lista de fuentes de OBS, usa sus "
             "nombres para decir qué es cada cosa que se ve.")
    if not descripcion_escena:
        return base
    return (base + "\n\n" + _("Lo que OBS informa de la escena al aire:")
            + "\n" + descripcion_escena)


def descripcion_con_video(descripcion_escena, texto):
    """La descripción de OBS con lo que Guyrapu muestra, si lo hay."""
    if not texto:
        return descripcion_escena
    pieza = _(MOSTRANDO).format(texto=texto)
    pedido = _(PEDIDO_VIDEO)
    partes = [descripcion_escena, pieza + " " + pedido]
    return "\n\n".join(parte for parte in partes if parte)


def max_tokens(largo, piensa, tope_salida):
    """El presupuesto visible, con extra si el modelo piensa y con tope."""
    base = _BASE_POR_LARGO.get(largo, _BASE_POR_LARGO[MEDIA])
    if piensa:
        base += _EXTRA_RAZONAMIENTO
    if isinstance(tope_salida, bool):
        return base
    if isinstance(tope_salida, int):
        return min(base, tope_salida)
    return base


@dataclass
class _Pendiente:
    imagen: bytes
    fuente: str
    hora: str


class Conversacion:
    """La única fuente de verdad de la conversación en curso."""

    def __init__(self):
        self.sesion = str(uuid.uuid4())
        self.mensajes = []
        self.filas = []
        self.partes = []
        self._pendiente = None

    def agregar_captura(self, imagen, fuente, hora):
        if self._pendiente is not None:
            # Traductores: fila del historial; {fuente} es OBS o TikTok y {hora} la hora.
            anterior = _("Captura: {fuente}, {hora}").format(
                fuente=self._pendiente.fuente, hora=self._pendiente.hora)
            for i in range(len(self.filas) - 1, -1, -1):
                if self.filas[i] == anterior:
                    del self.filas[i]
                    del self.partes[i]
                    break
        self._pendiente = _Pendiente(imagen, fuente, hora)
        # Traductores: fila del historial; {fuente} es OBS o TikTok y {hora} la hora.
        self.filas.append(_("Captura: {fuente}, {hora}").format(
            fuente=fuente, hora=hora))
        self.partes.append((TIPO_CAPTURA, f"{fuente}, {hora}"))

    def hay_captura(self):
        if self._pendiente is not None:
            return True
        return any(m.imagen is not None for m in self.mensajes)

    def preparar(self, texto, pregunta_inicial):
        if not self.hay_captura():
            raise SinCaptura("la conversación necesita una captura")
        vacio = not texto or not str(texto).strip()
        if vacio:
            if self._pendiente is None:
                raise SinTexto("no hay texto ni captura nueva")
            efectivo = pregunta_inicial
        else:
            efectivo = texto
        imagen = self._pendiente.imagen \
            if self._pendiente is not None else None
        return list(self.mensajes) + [
            protocolos.Mensaje("usuario", efectivo, imagen)]

    def confirmar(self, texto_enviado, respuesta):
        imagen = self._pendiente.imagen \
            if self._pendiente is not None else None
        self.mensajes.append(protocolos.Mensaje(
            "usuario", texto_enviado, imagen))
        self.mensajes.append(protocolos.Mensaje("asistente", respuesta))
        # Traductores: filas del historial; {texto} es lo escrito o respondido.
        self.filas.append(_("Pregunta: {texto}").format(texto=texto_enviado))
        self.filas.append(_("Respuesta: {texto}").format(texto=respuesta))
        self.partes.append((TIPO_PREGUNTA, texto_enviado))
        self.partes.append((TIPO_RESPUESTA, respuesta))
        self._pendiente = None

    def nueva(self):
        self.sesion = str(uuid.uuid4())
        self.mensajes = []
        self.filas = []
        self.partes = []
        self._pendiente = None
