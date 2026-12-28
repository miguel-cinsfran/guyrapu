# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Los textos de Guy: dos por gesto y tres o cuatro por situación."""
from guyrapu.core.idioma import _, N_, ngettext
from guyrapu.ui.guy.momento import DIA, NOCHE
from guyrapu.ui.guy.textos_monte import DE_NOCHE as DE_NOCHE_MONTE
from guyrapu.ui.guy.textos_monte import FRASES_CON_DATOS
from guyrapu.ui.guy.textos_monte import TEXTOS as TEXTOS_MONTE
from guyrapu.ui.guy.visitas import TEXTOS as TEXTOS_VISITAS

TEXTOS = {
    "cantar": (
        N_("Guy da una campanada que cruza el monte."),
        N_("Guy abre el pico y el aire suena a campana."),
    ),
    "cantar_alto": (
        N_("Guy sube a la rama alta y canta desde lo más alto del monte."),
        N_("Guy sube, canta una campanada desde la rama alta y baja planeando."),
    ),
    "martillear": (
        N_("Guy golpea cinco veces, como un herrero en su yunque."),
        N_("Guy da cinco campanadas seguidas y no falla ninguna."),
    ),
    "media_vuelta": (
        N_("Guy salta, cae de espaldas y vuelve de otro salto."),
        N_("Guy gira en el aire, muestra la espalda y vuelve."),
    ),
    "aletear": (
        N_("Guy bate las alas sin soltarse de la rama."),
        N_("Guy bate las alas hasta levantar viento."),
    ),
    "vuelo": (
        N_("Guy vuela en círculo sobre la rama y aterriza en su sitio."),
        N_("Guy despega, da una vuelta entera y se posa donde estaba."),
    ),
    "estirar_ala": (
        N_("Guy estira un ala entera y abre la cola."),
        N_("Guy se estira de un lado, como un guerrero antes de la batalla."),
    ),
    "acicalar_pecho": (
        N_("Guy se arregla el pecho. Un campeón cuida sus plumas."),
        N_("Guy se peina el pecho, pluma por pluma."),
    ),
    "acicalar_ala": (
        N_("Guy repasa el ala con el pico. Todo en orden."),
        N_("Guy se peina un ala, muy concentrado."),
    ),
    "sacudirse": (
        N_("Guy se esponja, se sacude entero y queda como nuevo."),
        N_("Guy sacude las plumas, de la cabeza a la cola."),
    ),
    "ladear": (
        N_("Guy ladea la cabeza. Algo le llamó la atención."),
        N_("Guy inclina la cabeza hacia un lado y hacia el otro, curioso."),
    ),
    "mirar_atras": (
        N_("Guy vigila su espalda. No hay nadie."),
        N_("Guy gira la cabeza y mira hacia atrás, por si acaso."),
    ),
    "frotarse": (
        N_("Guy frota la mejilla contra el ala. Que nadie se entere."),
        N_("Guy apoya la cara en el ala y cierra los ojos un momento."),
    ),
    "comer_fruta": (
        N_("Guy atrapa una fruta y se la traga entera."),
        N_("Guy se come una fruta de un bocado y cierra los ojos, feliz."),
    ),
    "limpiar_pico": (
        N_("Guy afila el pico contra la rama, de un lado y del otro."),
        N_("Guy se agacha y limpia el pico en la rama."),
    ),
    "bostezar": (
        N_("Guy bosteza. Hasta los campeones se cansan."),
        N_("Guy abre el pico en un bostezo enorme y disimula."),
    ),
    "reverencia": (
        N_("Guy abre las alas y le dedica una reverencia a su público."),
        N_("Guy se inclina con las alas abiertas, como en un gran teatro."),
    ),
    "saludar": (
        N_("Guy levanta un ala y saluda a todo el monte."),
        N_("Guy saluda con un ala en alto."),
    ),
    "bailar": (
        N_("Guy baila de un lado al otro, con mucho ritmo."),
        N_("Guy mueve las alas al compás. Nadie baila así en el monte."),
    ),
    "auriculares": (
        N_("Guy se pone los auriculares y sigue el ritmo con la cabeza."),
        N_("Guy escucha música con los ojos cerrados."),
    ),
    "una_pata": (
        N_("Guy hace equilibrio en una pata, muy serio."),
        N_("Guy levanta una pata y se mantiene firme. Casi."),
    ),
    "tambalear": (
        N_("Guy pierde el equilibrio, aletea y disimula."),
        N_("Guy casi se cae. Aquí no ha pasado nada."),
    ),
    "abanicar_cola": (
        N_("Guy abre y cierra la cola como un abanico."),
        N_("Guy muestra la cola, orgulloso."),
    ),
    "asentir": (
        N_("Guy asiente, muy solemne."),
        N_("Guy dice que sí con la cabeza."),
    ),
    "negar": (
        N_("Guy dice que no con la cabeza, sin dudar."),
        N_("Guy no está de acuerdo, y se nota."),
    ),
    "guino": (
        N_("Guy guiña un ojo. Es un secreto."),
        N_("Guy hace un guiño y vuelve a ponerse serio."),
    ),
    "inflarse": (
        N_("Guy se infla hasta parecer una bola de plumas."),
        N_("Guy quiere verse enorme y termina redondo."),
    ),
    "pasear": (
        N_("Guy recorre su rama a saltitos, como un guardián."),
        N_("Guy va hasta la punta de la rama, mira y vuelve."),
    ),
    "escuchar": (
        N_("Guy cierra los ojos y escucha el monte."),
        N_("Guy estira el cuello. Oye algo a lo lejos."),
    ),
    "gran_campanada": (
        N_("Guy abre las alas y da la gran campanada. Tiembla la rama."),
        N_("La gran campanada de Guy enciende el sol. Caen hojas de los árboles."),
    ),
    "gran_campanada_alto": (
        N_("Guy sube a la rama alta y da la gran campanada desde lo más alto."),
        N_("Guy sube, da la gran campanada en la rama alta y baja planeando."),
    ),
    "afinar_alto": (
        N_("Guy sube a la rama alta, afina la voz y saluda desde allí."),
        N_("Guy afina la voz en la rama alta y baja planeando."),
    ),
    "desplegar": (
        N_("Guy despliega las alas, una pluma tras otra, y se hace enorme."),
        N_("Guy abre las alas muy despacio, hasta tapar el sol."),
    ),
    "picada": (
        N_("Guy sube hasta perderse, cae en picada y clava las patas en la rama."),
        N_("Guy cae en picada desde el cielo. Después mira si alguien lo vio."),
    ),
    "planear": (
        N_("Guy planea contra el viento sin mover una pluma."),
        N_("Guy planea sobre las copas de los árboles."),
    ),
    "contra_viento": (
        N_("Viene un vendaval. Guy clava las uñas en la rama y no se mueve."),
        N_("Guy aguanta el viento de frente. Cuando para, está despeinado."),
    ),
    "eco": (
        N_("Guy canta. Desde el otro lado del monte, alguien le contesta."),
        N_("Guy da una campanada, otra le responde a lo lejos y él salta de alegría."),
    ),
    "sacar_pecho": (
        N_("Guy saca pecho como un héroe de estatua. Se le escapa un trino."),
        N_("Guy posa como un héroe, hasta que se le escapa un trino."),
    ),
    "vigilar": (
        N_("Guy vigila el horizonte. Todo tranquilo."),
        N_("Guy recorre el monte con la mirada, de una punta a la otra."),
    ),
    "cosquillas": (
        N_("Guy tiene cosquillas y se le acaba la solemnidad."),
        N_("Guy se ríe y se retuerce. Adiós al héroe."),
    ),
    "despertar": (
        N_("Guy se despierta y se sacude, como si nunca hubiera dormido."),
        N_("Guy abre los ojos, se estira y finge que vigilaba."),
    ),
    "dormitar": (
        N_("Guy duerme con la cabeza sobre la espalda."),
        N_("Guy sueña con la gran campanada."),
    ),
}
TEXTOS.update(TEXTOS_MONTE)
TEXTOS.update(TEXTOS_VISITAS)

DE_NOCHE = {
    "gran_campanada": {
        1: N_("La gran campanada de Guy enciende la luna. Caen hojas de los árboles."),
    },
    "desplegar": {
        1: N_("Guy abre las alas muy despacio, hasta tapar la luna."),
    },
    "al_aire": {
        0: N_("Guy tiene la luna a la espalda: el directo está al aire."),
    },
}
DE_NOCHE.update(DE_NOCHE_MONTE)

FRASES_DE_SITUACION = {
    "sin_conexion": (
        N_("Guy espera el próximo directo desde la rama más alta."),
        N_("Guy es un pájaro campana, el ave nacional de Paraguay."),
        N_("Guyrapu es el nombre guaraní del pájaro campana. Guy lo lleva con orgullo."),
        N_("El pájaro campana es una de las aves que más fuerte cantan del mundo. Guy lo sabe."),
    ),
    "leyendo": (
        N_("Guy sigue el chat desde lo alto."),
        N_("Guy escucha cada mensaje. No se le escapa ninguno."),
        N_("Guy monta guardia junto al chat."),
    ),
    "en_pausa": (
        N_("Guy guarda silencio mientras la lectura está en pausa."),
        N_("Guy espera con el pico cerrado. Le cuesta."),
    ),
    "al_aire": (
        N_("Guy tiene el sol a la espalda: el directo está al aire."),
        N_("Guy sale en el directo y mantiene la pose."),
        N_("Guy canta bajito: hay gente escuchando."),
    ),
}


def _frases(tabla, clave, momento):
    frases = tabla[clave]
    if momento != NOCHE or clave not in DE_NOCHE:
        return frases
    cambios = DE_NOCHE[clave]
    return tuple(cambios.get(i, frase) for i, frase in enumerate(frases))


def texto_de_gesto(gesto, azar, momento=DIA):
    """Una de las dos frases del gesto, traducida y elegida al azar."""
    return _(azar.choice(_frases(TEXTOS, gesto, momento)))


def texto_de_situacion(situacion, azar, momento=DIA):
    """Una de las frases de la situación, traducida y elegida al azar."""
    return _(azar.choice(_frases(FRASES_DE_SITUACION, situacion, momento)))


def texto_con_datos(datos, azar):
    """Una frase con un dato del directo que llegue a su mínimo, o None."""
    if not datos:
        return None
    disponibles = [frase for frase in FRASES_CON_DATOS
                   if datos.get(frase[1], 0) >= frase[2]]
    if not disponibles:
        return None
    _clave, dato, _minimo, singular, plural = azar.choice(disponibles)
    n = datos[dato]
    return ngettext(singular, plural, n).format(n=n)
