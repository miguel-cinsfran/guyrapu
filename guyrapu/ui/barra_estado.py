# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Anchos y textos de la barra de estado (lógica pura, sin wx).

Orden de los 4 campos: 0 estado de la conexión, 1 voz con velocidad y
volumen, 2 cola y leídos, 3 total de Super Chats. Los proporcionales reparten
lo que sobra; los fijos se miden con la fuente real más un margen.
"""

from guyrapu.core.idioma import N_, _

_MARGEN = 24
RAYA = "—"
# Traductores: texto de la voz en la columna y en la barra cuando no hay una elegida.
SIN_VOZ = N_("Sin voz elegida")

# Campo fijo: índice en la barra y muestra que siempre entra entera.
_FIJOS = (
    (2, "Cola: 9999, leídos: 99999"),
    (3, "Super Chats: 999 (US$99999.99)"),
)


def anchos_barra_estado(medir):
    """Lista de 4 anchos para SetStatusWidths; medir(texto) da píxeles."""
    # El título del directo ya se ve arriba, así que la voz lleva más lugar.
    anchos = [-2, -3, 0, 0]
    for indice, muestra in _FIJOS:
        anchos[indice] = medir(muestra) + _MARGEN
    return anchos


def _valor(valor):
    return RAYA if valor is None else valor


def _nombre_voz(nombre):
    nombre = _valor(nombre) if nombre else RAYA
    if len(nombre) > 28:
        nombre = nombre[:25] + "..."
    return nombre


def textos_barra_estado(conectado, titulo, silenciada, voz, velocidad,
                        volumen, cola, leidos, superchats, mostrar_superchats,
                        conectando=False):
    """Los cuatro textos de la barra, sin tocar la ventana ni leer nada."""
    sin_tts = _(" [lectura silenciada]") if silenciada else ""
    if conectando:
        # Traductores: {sin_tts} avisa si la lectura está silenciada.
        estado = _("Conectando{sin_tts}").format(sin_tts=sin_tts)
    elif conectado and titulo:
        if len(titulo) > 35:
            titulo = titulo[:32] + "..."
        # Traductores: {titulo} es el vídeo; {sin_tts} avisa si la lectura está silenciada.
        estado = _("Conectado: {titulo}{sin_tts}").format(
            titulo=titulo, sin_tts=sin_tts)
    elif conectado:
        # Traductores: {sin_tts} avisa si la lectura está silenciada.
        estado = _("Conectado{sin_tts}").format(sin_tts=sin_tts)
    else:
        # Traductores: {sin_tts} avisa si la lectura está silenciada.
        estado = _("Desconectado{sin_tts}").format(sin_tts=sin_tts)
    if not voz or voz == RAYA:
        sonido = _(SIN_VOZ)
    else:
        # Traductores: {nombre} es la voz activa; la raya indica que no hay dato.
        sonido = _("Voz: {nombre}, velocidad {velocidad}, volumen {volumen} %").format(
            nombre=_nombre_voz(voz), velocidad=_valor(velocidad),
            volumen=_valor(volumen))
    # Traductores: la raya indica que no hay dato.
    espera = _("Cola: {n}, leídos: {leidos}").format(
        n=_valor(cola), leidos=_valor(leidos))
    ultimo = _valor(superchats) if mostrar_superchats else ""
    return [estado, sonido, espera, ultimo]
