# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los textos de Guy: dos frases por gesto y frases por situación."""
from guyrapu.core.idioma import _, N_

TEXTOS = {
    "cantar": (
        N_("Guy canta y suena como una campana."),
        N_("Guy echa la cabeza hacia atrás y da una campanada."),
    ),
    "martillear": (
        N_("Guy canta en golpes cortos, como un martillo."),
        N_("Guy da cinco golpes de campana seguidos."),
    ),
    "media_vuelta": (
        N_("Guy salta, cae de espaldas y vuelve con otro salto."),
        N_("Guy gira en el aire y muestra la espalda."),
    ),
    "aletear": (
        N_("Guy aletea sin soltarse de la rama."),
        N_("Guy bate las alas con ganas."),
    ),
    "vuelo": (
        N_("Guy da una vuelta volando y vuelve a la rama."),
        N_("Guy vuela en círculo y aterriza donde estaba."),
    ),
    "estirar_ala": (
        N_("Guy estira un ala y abre la cola."),
        N_("Guy se estira de un lado."),
    ),
    "acicalar_pecho": (
        N_("Guy se acomoda las plumas del pecho."),
        N_("Guy se arregla el pecho con el pico."),
    ),
    "acicalar_ala": (
        N_("Guy se peina el ala con el pico."),
        N_("Guy repasa las plumas del ala, una por una."),
    ),
    "sacudirse": (
        N_("Guy se esponja y se sacude entero."),
        N_("Guy sacude las plumas, de la cabeza a la cola."),
    ),
    "ladear": (
        N_("Guy inclina la cabeza hacia un lado y hacia el otro."),
        N_("Guy ladea la cabeza con curiosidad."),
    ),
    "mirar_atras": (
        N_("Guy gira la cabeza y mira hacia atrás."),
        N_("Guy vigila lo que pasa a su espalda."),
    ),
    "frotarse": (
        N_("Guy se frota la mejilla contra el ala."),
        N_("Guy apoya la cara en su ala y cierra los ojos."),
    ),
    "comer_fruta": (
        N_("Guy se come una fruta de un bocado."),
        N_("Guy encuentra una fruta y se la traga entera."),
    ),
    "limpiar_pico": (
        N_("Guy se limpia el pico en la rama."),
        N_("Guy frota el pico contra la rama, de un lado y del otro."),
    ),
    "bostezar": (
        N_("Guy bosteza con todo el pico."),
        N_("Guy abre el pico en un bostezo enorme."),
    ),
    "reverencia": (
        N_("Guy hace una reverencia con las alas abiertas."),
        N_("Guy se inclina como en un teatro."),
    ),
    "saludar": (
        N_("Guy saluda con un ala."),
        N_("Guy levanta un ala y la agita."),
    ),
    "bailar": (
        N_("Guy baila de un lado al otro."),
        N_("Guy sigue el ritmo con las alas."),
    ),
    "auriculares": (
        N_("Guy se pone los auriculares y mueve la cabeza."),
        N_("Guy escucha música con los ojos cerrados."),
    ),
    "una_pata": (
        N_("Guy hace equilibrio en una pata."),
        N_("Guy levanta una pata y no se cae."),
    ),
    "tambalear": (
        N_("Guy pierde el equilibrio y lo recupera aleteando."),
        N_("Guy casi se cae de la rama."),
    ),
    "abanicar_cola": (
        N_("Guy abre y cierra la cola como un abanico."),
        N_("Guy muestra la cola, orgulloso."),
    ),
    "asentir": (
        N_("Guy dice que sí con la cabeza."),
        N_("Guy asiente."),
    ),
    "negar": (
        N_("Guy dice que no con la cabeza."),
        N_("Guy no está de acuerdo."),
    ),
    "guino": (
        N_("Guy guiña un ojo."),
        N_("Guy hace un guiño."),
    ),
    "inflarse": (
        N_("Guy se infla hasta parecer una bola de plumas."),
        N_("Guy se esponja del todo."),
    ),
    "pasear": (
        N_("Guy pasea por la rama a saltitos."),
        N_("Guy va hasta la punta de la rama y vuelve."),
    ),
    "escuchar": (
        N_("Guy cierra los ojos y escucha."),
        N_("Guy estira el cuello para oír mejor."),
    ),
    "gran_campanada": (
        N_("Guy abre las alas y da la gran campanada."),
        N_("Guy canta con las alas abiertas, rodeado de luz."),
    ),
    "cosquillas": (
        N_("Guy tiene cosquillas."),
        N_("Guy se ríe y se retuerce."),
    ),
    "despertar": (
        N_("Guy se despierta y se sacude."),
        N_("Guy abre los ojos y se estira."),
    ),
    "dormitar": (
        N_("Guy duerme con la cabeza sobre la espalda."),
        N_("Guy sigue dormido."),
    ),
    "adormecerse": (
        N_("Guy se adormece despacio."),
        N_("Guy empieza a dormirse."),
    ),
    "dormirse": (
        N_("Guy se queda dormido."),
        N_("Guy cierra los ojos y se duerme."),
    ),
}

FRASES_DE_SITUACION = {
    "sin_conexion": (
        N_("Guy espera el próximo directo en su rama."),
        N_("Guy es un pájaro campana, el ave nacional de Paraguay."),
        N_("Guy tiene el pico listo para el próximo directo."),
    ),
    "leyendo": (
        N_("Guy sigue el chat."),
        N_("Guy escucha cada mensaje."),
        N_("Guy no se pierde un mensaje."),
    ),
    "en_pausa": (
        N_("Guy espera con el pico cerrado."),
        N_("Guy guarda silencio mientras la lectura está en pausa."),
    ),
    "al_aire": (
        N_("Guy sale en el directo."),
        N_("Guy se puso los auriculares para el directo."),
        N_("Guy canta bajito: hay gente escuchando."),
    ),
}


def texto_de_gesto(gesto, azar):
    """Una de las dos frases del gesto, traducida y elegida al azar."""
    return _(azar.choice(TEXTOS[gesto]))


def texto_de_situacion(situacion, azar):
    """Una de las frases de la situación, traducida y elegida al azar."""
    return _(azar.choice(FRASES_DE_SITUACION[situacion]))
