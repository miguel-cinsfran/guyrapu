# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Frases del estado y las acciones de transmisión de OBS."""

from guyrapu.capture.estado_sesion import _duracion
from guyrapu.core.idioma import N_, _

_TEXTO_SIN_ESCENA = N_("No se pudo obtener la escena actual")


def frase_transmision(activa, segundos, perdidos, totales) -> str:
    """Describe el estado de la transmisión sin ruido innecesario."""
    if not activa:
        return _("Transmisión detenida")
    frase = _("Transmisión activa desde hace {duracion}").format(duracion=_duracion(int(segundos)))
    if perdidos:
        # El total da la medida: 4 fotogramas de 100 es un problema; de
        # 100 000, no.
        de_cuantos = _(" de {t}").format(t=int(totales)) if totales else ""
        frase += _(", {n}{de} fotogramas perdidos").format(n=int(perdidos), de=de_cuantos)
    return frase


def frase_estado(ultimo, destino, confirmado, ultima_frase, retraso) -> str:
    """Frase del estado del supervisor para F2, con el retraso del minuto."""
    if ultimo is not None and bool(ultimo.get("outputActive")):
        try:
            frase = frase_transmision(ultimo.get("outputActive"),
                                      ultimo.get("outputDuration", 0),
                                      ultimo.get("outputSkippedFrames", 0),
                                      ultimo.get("outputTotalFrames", 0))
        except Exception:
            frase = ""
        if frase:
            if confirmado is True:
                frase = _("{frase}, ya se ve en {destino}").format(
                    frase=frase, destino=destino)
            elif confirmado is False:
                frase = _("{frase}, sin confirmar en {destino}").format(
                    frase=frase, destino=destino)
            if retraso is not None:
                frase += _(", con el {n} por ciento de los fotogramas del "
                           "último minuto con retraso").format(n=retraso)
            return _("Directo a {destino}: {frase}").format(
                destino=destino, frase=frase)
    texto = (ultima_frase or "").strip()
    if texto.endswith("."):
        texto = texto[:-1].rstrip()
    return texto


def frase_grabacion(activa, en_pausa, codigo_tiempo) -> str:
    """Describe el estado de la grabación con el tiempo útil de OBS."""
    if not activa:
        return _("Grabación detenida")
    tiempo = str(codigo_tiempo).split(".", 1)[0]
    return (_("Grabación en pausa, {tiempo}") if en_pausa
            else _("Grabando, {tiempo}")).format(tiempo=tiempo)


def frase_escena_al_aire(escena) -> str:
    """Describe la escena que OBS está mostrando al público."""
    return _("Escena actual: {escena}").format(escena=escena) if escena else _(_TEXTO_SIN_ESCENA)


def frase_resultado(accion) -> str:
    """Traduce una acción de OBS a su confirmación audible."""
    return _({
        "transmision_iniciada": N_("Transmisión iniciada"),
        "transmision_detenida": N_("Transmisión detenida"),
        "grabacion_iniciada": N_("Grabación iniciada"),
        "grabacion_detenida": N_("Grabación detenida"),
        "grabacion_en_pausa": N_("Grabación en pausa"),
        "grabacion_reanudada": N_("Grabación reanudada"),
        "escena_cambiada": N_("Escena actual cambiada"),
    }[accion])


def sonido_resultado(accion) -> str:
    """Sonido propio de cada resultado de transmisión y grabación."""
    return {
        "transmision_iniciada": "al_aire",
        "transmision_detenida": "transmision_detenida",
        "grabacion_iniciada": "grabacion_iniciada",
        "grabacion_detenida": "grabacion_detenida",
        "grabacion_en_pausa": "grabacion_en_pausa",
        "grabacion_reanudada": "grabacion_reanudada",
    }[accion]
