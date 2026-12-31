# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué motor y qué nombre de voz usar desde una fila de Administrar voces.

Una sola razón para cambiar: de qué paquete y voz sale el par motor y nombre
que guarda la app, si se puede usar y por qué no. El comando comprueba,
resuelve y avisa; cada sitio decide en su `al_usar` qué hace con la voz.
"""

from __future__ import annotations

from guyrapu.core import voces_disponibles, voces_naturales_fichas
from guyrapu.core.idioma import _
from guyrapu.ui.accesibilidad import anunciar
from guyrapu.ui.lista_pura import MOTIVO_UNA_FILA
from guyrapu.voice import escala_voz, motores, proveedores
from guyrapu.voice import sound_player as _snd


def motor_de(entrada) -> str:
    """El motor del equipo que corresponde al paquete de una fila."""
    motor = voces_disponibles.motor_de(entrada)
    if motor == voces_naturales_fichas.PROVEEDOR:
        return proveedores.PREDETERMINADO
    return motor


def motor_disponible(entrada) -> bool:
    """Si el motor del paquete existe y sirve en este equipo."""
    motor = motor_de(entrada)
    return motor in motores.MOTORES and not motores.motivo_no_disponible(motor)


def resolver(entrada, indice):
    """Devuelve (motor, nombre, motivo); el motivo vacío si se puede usar.

    El nombre es el que da el motor del equipo, no el del catálogo: se lee
    al usarlo para incluir la voz recién instalada.
    """
    if entrada.instalado is None:
        nombre = voces_disponibles.nombre(entrada)
        return "", "", _("{nombre} no está instalado.").format(nombre=nombre)
    motor = motor_de(entrada)
    motivo = motores.motivo_no_disponible(motor)
    if motivo:
        return "", "", motivo
    voces = voces_disponibles.voces(entrada)
    nombre_catalogo = ""
    if 0 <= indice < len(voces):
        nombre_catalogo = str(voces[indice].get("nombre") or "")
    nombres = motores.listar_voces(motor)
    posicion = escala_voz.resolver_voz(nombre_catalogo, nombres)
    if posicion is None:
        faltante = nombre_catalogo or voces_disponibles.nombre(entrada)
        return "", "", _(
            "No se encontró {nombre} entre las voces del motor.").format(
                nombre=faltante)
    return motor, nombres[posicion], ""


def objetivo_espera(paquetes, accion, fila):
    """El paquete y la voz que ofrece la espera tras instalar, o None.

    Solo se ofrece con un paquete, al instalarlo, si su motor sirve y tiene
    voces. Si el paquete trae varias, se usa la que estaba elegida.
    """
    if accion != "instalar" or len(paquetes) != 1:
        return None
    paquete = paquetes[0]
    if not motor_disponible(paquete) or not voces_disponibles.voces(paquete):
        return None
    identificador = voces_disponibles.identificador(paquete)
    indice = 0
    if (fila is not None
            and voces_disponibles.identificador(fila.paquete) == identificador):
        indice = fila.indice
    return identificador, indice


def usar(filas, al_usar, texto_vacio=""):
    """Comprueba la fila elegida, avisa y llama a `al_usar(motor, voz)`."""
    filas = list(filas)
    if not filas:
        return _fallo(texto_vacio or _("Sin selección"))
    if len(filas) > 1:
        return _fallo(_(MOTIVO_UNA_FILA) + ".")
    fila = filas[0]
    motor, nombre, motivo = resolver(fila.paquete, fila.indice)
    if motivo:
        return _fallo(motivo)
    resultado = al_usar(motor, nombre)
    if isinstance(resultado, tuple):
        texto, sonido = resultado
    else:
        texto, sonido = resultado, "listo"
    _snd.reproducir(sonido)
    if texto:
        anunciar(texto)
    return True


def _fallo(motivo):
    _snd.reproducir("error")
    anunciar(motivo)
    return False
