# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo se vota y se cuenta una encuesta.

Puro y sin wx. Única razón para cambiar: cómo se registran los votos, cuándo
se cierra una encuesta y cómo se resume.
"""

from __future__ import annotations

from guyrapu.core.idioma import _, ngettext
from guyrapu.interaction import comandos
from guyrapu.interaction.evento import persona
from guyrapu.interaction.partes_tarjeta import (
    SECUNDARIO, TITULO, Renglon, Tramo)


MINIMO_OPCIONES = 2
MAXIMO_OPCIONES = 9


class Encuesta:
    """Una encuesta votable con `!` y el número de la opción."""

    def __init__(self, pregunta, opciones, segundos=None):
        self.pregunta = pregunta
        self.opciones = tuple(opciones)
        self.segundos = segundos
        self._inicio: float | None = None
        self._cerrada = False
        self._votantes: dict[tuple[str, str], int] = {}

    def abrir(self, ahora) -> None:
        """Marca el comienzo de la encuesta."""
        self._inicio = ahora
        self._cerrada = False

    def votar(self, evento, ahora) -> int | None:
        """Anota el voto y devuelve la opción contada, o None."""
        if not self.abierta(ahora):
            return None
        invocacion = comandos.leer(evento.texto)
        if invocacion is None or not invocacion.nombre.isdecimal():
            return None
        numero = int(invocacion.nombre)
        if not 1 <= numero <= len(self.opciones):
            return None
        quien = persona(evento)
        if quien in self._votantes:
            return None
        self._votantes[quien] = numero - 1
        return numero

    def votos(self) -> list[int]:
        """Los votos de cada opción, en el orden de las opciones."""
        conteo = [0] * len(self.opciones)
        for indice in self._votantes.values():
            conteo[indice] += 1
        return conteo

    def total(self) -> int:
        """Cuántas personas votaron."""
        return len(self._votantes)

    def segundos_restantes(self, ahora) -> int | None:
        """Los segundos que le quedan, o None si no tiene tiempo."""
        if self.segundos is None or self._inicio is None:
            return None
        return int(self._inicio + self.segundos - ahora)

    def cerrar(self) -> None:
        """Cierra la encuesta a mano."""
        self._cerrada = True

    def abierta(self, ahora) -> bool:
        """Si todavía acepta votos."""
        if self._cerrada or self._inicio is None:
            return False
        if self.segundos is None:
            return True
        return ahora - self._inicio < self.segundos

    def ganadoras(self) -> list[int]:
        """Los números de las opciones con más votos, o vacío sin votos."""
        conteo = self.votos()
        if not any(conteo):
            return []
        maximo = max(conteo)
        return [numero for numero, votos in enumerate(conteo, 1)
                if votos == maximo]

    def resumen(self, ahora) -> str:
        """La encuesta en una frase, para F2 y para el cierre."""
        partes = []
        # Traductores: resumen de una encuesta; {pregunta} es su pregunta.
        cabecera = _("Encuesta: {pregunta}.").format(pregunta=self.pregunta)
        if self.pregunta.rstrip().endswith(("?", "!")):
            cabecera = cabecera.rstrip()
            if cabecera.endswith("."):
                cabecera = cabecera[:-1]
        partes.append(cabecera)
        for numero, (opcion, votos) in enumerate(
                zip(self.opciones, self.votos()), 1):
            partes.append(
                # Traductores: una opción de la encuesta; {numero} es su número, {opcion} su texto y {votos} cuántos votos tiene.
                _("{numero}, {opcion}: {votos}.").format(
                    numero=numero, opcion=opcion,
                    votos=ngettext("{n} voto", "{n} votos",
                                   votos).format(n=votos)))
        total = self.total()
        partes.append(
            # Traductores: total de votos de una encuesta.
            _("Total: {votos}.").format(
                votos=ngettext("{n} voto", "{n} votos",
                               total).format(n=total)))
        if not self.abierta(ahora):
            # Traductores: una encuesta que ya no acepta votos.
            partes.append(_("Cerrada."))
        elif self.segundos is not None:
            restante = self.segundos_restantes(ahora)
            partes.append(
                # Traductores: tiempo que le queda a una encuesta; {n} son los segundos.
                ngettext("Queda {n} segundo.", "Quedan {n} segundos.",
                         restante).format(n=restante))
        return " ".join(partes)


def _unir_o(textos) -> str:
    if len(textos) == 1:
        return textos[0]
    if len(textos) == 2:
        return _("{uno} o {otro}").format(uno=textos[0], otro=textos[1])
    return _("{primeros} o {ultimo}").format(
        primeros=", ".join(textos[:-1]), ultimo=textos[-1])


def _unir_y(textos) -> str:
    if len(textos) == 1:
        return textos[0]
    if len(textos) == 2:
        return _("{a} y {b}").format(a=textos[0], b=textos[1])
    return _("{primeros} y {ultimo}").format(
        primeros=", ".join(textos[:-1]), ultimo=textos[-1])


def _lineas_opciones(encuesta) -> list[str]:
    lineas = []
    for numero, (opcion, votos) in enumerate(
            zip(encuesta.opciones, encuesta.votos()), 1):
        lineas.append(
            # Traductores: una opción en la tarjeta de la encuesta; {numero} es su número, {opcion} su texto y {votos} cuántos votos tiene.
            _("{numero}. {opcion}: {votos}").format(
                numero=numero, opcion=opcion,
                votos=ngettext("{n} voto", "{n} votos", votos).format(
                    n=votos)))
    return lineas


def _texto_para_votar(encuesta) -> str:
    numeros = [f"!{numero}"
               for numero in range(1, len(encuesta.opciones) + 1)]
    return _("Escribe {opciones} en el chat.").format(
        opciones=_unir_o(numeros))


def _ultima_linea(encuesta, ahora) -> str:
    ultima = _texto_para_votar(encuesta)
    if encuesta.abierta(ahora) and encuesta.segundos is not None:
        restante = encuesta.segundos_restantes(ahora)
        ultima += " " + ngettext(
            "Queda {n} segundo.", "Quedan {n} segundos.",
            restante).format(n=restante)
    return ultima


def texto_en_video(encuesta, ahora) -> str:
    """La encuesta abierta tal como se ve en el vídeo, en renglones."""
    return "\n".join([encuesta.pregunta, *_lineas_opciones(encuesta),
                      _ultima_linea(encuesta, ahora)])


def _final(encuesta) -> str:
    ganadoras = encuesta.ganadoras()
    if not ganadoras:
        return _("Nadie votó.")
    if len(ganadoras) == 1:
        return _("Ganó {opcion}.").format(
            opcion=encuesta.opciones[ganadoras[0] - 1])
    nombres = [encuesta.opciones[numero - 1] for numero in ganadoras]
    return _("Empate entre {opciones}.").format(opciones=_unir_y(nombres))


def resultado_en_video(encuesta) -> str:
    """El resultado de la encuesta tal como se ve en el vídeo."""
    return "\n".join([encuesta.pregunta, *_lineas_opciones(encuesta),
                      _final(encuesta)])


def _renglones_opciones(encuesta) -> list:
    total = encuesta.total()
    renglones = []
    for numero, (opcion, votos) in enumerate(
            zip(encuesta.opciones, encuesta.votos()), 1):
        renglones.append(Renglon(
            (Tramo(
                # Traductores: el nombre de una opción en la tarjeta de la encuesta; {numero} es su número y {opcion} su texto.
                _("{numero}. {opcion}").format(numero=numero, opcion=opcion)),),
            valor=ngettext("{n} voto", "{n} votos", votos).format(n=votos),
            fraccion=votos / total if total else 0.0))
    return renglones


def partes_en_video(encuesta, ahora) -> tuple:
    """La encuesta abierta en renglones, con su barra debajo de cada opción."""
    return (Renglon((Tramo(encuesta.pregunta, TITULO),)),
            *_renglones_opciones(encuesta),
            Renglon((Tramo(_ultima_linea(encuesta, ahora), SECUNDARIO),),
                    escala=0.8))


def partes_resultado(encuesta) -> tuple:
    """El resultado de la encuesta en renglones, con el final en negrita."""
    return (Renglon((Tramo(encuesta.pregunta, TITULO),)),
            *_renglones_opciones(encuesta),
            Renglon((Tramo(_final(encuesta), TITULO),)))


def validar_encuesta(pregunta, opciones) -> str:
    """Un texto de error, o "" si la encuesta se puede abrir."""
    if not (pregunta or "").strip():
        # Traductores: validación de una encuesta del chat (error).
        return _("La encuesta necesita una pregunta.")
    if not MINIMO_OPCIONES <= len(opciones) <= MAXIMO_OPCIONES:
        # Traductores: validación de una encuesta del chat (error).
        return _("La encuesta necesita entre {minimo} y {maximo} "
                 "opciones.").format(minimo=MINIMO_OPCIONES,
                                     maximo=MAXIMO_OPCIONES)
    if any(not (opcion or "").strip() for opcion in opciones):
        # Traductores: validación de una encuesta del chat (error).
        return _("Ninguna opción de la encuesta puede estar vacía.")
    return ""
